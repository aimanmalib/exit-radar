"""Watchlist, state and alerts across two consecutive offline runs (recordings edited in a temp copy of the fixture)."""

import json
import shutil
import unittest

from exit_radar import watch
from tests.helpers import FIX, TempDirCase, run_cli


class TestAlerts(TempDirCase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.rec = self.tmp / "rec"
        shutil.copytree(FIX, self.rec)
        self.body = json.loads((self.rec / "listings.json").read_text(encoding="utf-8"))

    def edit(self, **ranks):
        """Second recording: later timestamp, coins re-ranked (symbol=new rank) or removed (symbol=None)."""
        body = json.loads(json.dumps(self.body))
        body["status"]["timestamp"] = "2026-12-09T18:00:00.000Z"
        keep = []
        for d in body["data"]:
            if d["symbol"] in ranks:
                if ranks[d["symbol"]] is None:
                    continue
                d["cmc_rank"] = ranks[d["symbol"]]
            keep.append(d)
        body["data"] = keep
        (self.rec / "listings.json").write_text(json.dumps(body), encoding="utf-8")
        rp = self.rec / "receipt.json"
        receipt = json.loads(rp.read_text(encoding="utf-8"))
        receipt["status_timestamp"] = body["status"]["timestamp"]
        rp.write_text(json.dumps(receipt), encoding="utf-8")

    def run_once(self, name, *extra):
        out = self.tmp / name
        rc, so, se = run_cli(["--offline", str(self.rec), "--out", str(out), *extra], self.env())
        alerts = json.loads((out / "alerts.json").read_text(encoding="utf-8")) if (out / "alerts.json").exists() else None
        return rc, so, se, alerts

    def test_first_run_has_no_alerts_and_writes_state(self):
        rc, _, err, alerts = self.run_once("a", "--watch", "YNG")
        self.assertEqual((rc, alerts), (0, []), err)
        state = json.loads((self.tmp / "state" / "last-run.json").read_text(encoding="utf-8"))
        self.assertEqual(state["coins"]["YNG"]["rate_pct"], 4.8)

    def test_crossing_into_higher_rate_cell(self):
        self.run_once("a", "--watch", "YNG")
        self.edit(YNG=104)
        rc, out, err, alerts = self.run_once("b", "--watch", "YNG")
        self.assertEqual(rc, 0, err)
        self.assertEqual(len(alerts), 1)
        a = alerts[0]
        self.assertEqual((a["kind"], a["from_rate_pct"], a["to_rate_pct"]), ("higher_rate_cell", 4.8, 14.0))
        self.assertEqual((a["from_cell"], a["to_cell"], a["rank_before"], a["rank_now"]), ("1-100 x 0-11", "101-500 x 0-11", 100, 104))
        self.assertEqual((a["run_before"], a["run_now"]), ("2026-12-09T12:00:00.000Z", "2026-12-09T18:00:00.000Z"))
        self.assertIn("ALERT YNG", out)

    def test_fail_on_alert_exit_code(self):
        self.run_once("a", "--watch", "YNG")
        self.edit(YNG=104)
        rc, _, _, alerts = self.run_once("b", "--watch", "YNG", "--fail-on-alert")
        self.assertEqual((rc, len(alerts)), (3, 1))

    def test_fail_on_alert_without_alert_is_zero(self):
        rc, _, _, _ = self.run_once("a", "--watch", "YNG", "--fail-on-alert")
        self.assertEqual(rc, 0)

    def test_coin_missing_from_listing(self):
        self.run_once("a", "--watch", "EDG")
        self.edit(EDG=None)
        _, _, err, alerts = self.run_once("b", "--watch", "EDG")
        self.assertEqual([a["kind"] for a in alerts], ["left_top_1000"])
        a = alerts[0]
        self.assertTrue(a["to_cell"].startswith("1001-"), a)
        self.assertTrue(a["rate_is_lower_bound"])
        self.assertIsNone(a["rank_now"])
        self.assertIn("EDG", err)  # reported as not in this listing

    def test_move_to_lower_rate_cell_is_silent(self):
        self.run_once("a", "--watch", "FRT")  # 501-1000 x 48+ (6.1)
        self.edit(FRT=400)  # 101-500 x 48+ (1.2)
        _, _, _, alerts = self.run_once("b", "--watch", "FRT")
        self.assertEqual(alerts, [])

    def test_min_rise_threshold_from_config(self):
        self.run_once("a", "--watch", "YNG")
        self.edit(YNG=104)
        prev = watch.load_state(self.tmp / "state" / "last-run.json")
        self.assertIsNotNone(prev)
        # rise is 14 - 4.8 = 9.2 points: a 10-point threshold suppresses it
        from exit_radar import config, model
        cfg = config.load(self.env())
        bands = model.Bands(json.loads((FIX / "aktuari" / "client-data.json").read_text(encoding="utf-8"))["bands"])
        moved = model.score({"rank": 104, "symbol": "YNG", "name": "Young Coin", "cmc_id": 11}, [11, "2026-01"], "2026-12", bands)
        moved["watched"] = False
        entries = watch.resolve(["YNG"], [moved], prev)
        self.assertEqual(len(watch.alerts(prev, entries, [moved], bands, "2026-12-09T18:00Z", 1000, 10)), 0)
        self.assertEqual(len(watch.alerts(prev, entries, [moved], bands, "2026-12-09T18:00Z", 1000,
                                          cfg["alert"]["min_rise_pp"])), 1)

    def test_ambiguous_symbol_takes_best_rank(self):
        for d in self.body["data"]:
            if d["symbol"] == "MID":
                d["symbol"] = "BTC"
        (self.rec / "listings.json").write_text(json.dumps(self.body), encoding="utf-8")
        rc, _, err, _ = self.run_once("a", "--watch", "BTC")
        self.assertEqual(rc, 0, err)
        wl = json.loads((self.tmp / "a" / "watchlist.json").read_text(encoding="utf-8"))["symbols"]
        self.assertEqual((wl[0]["cmc_id"], wl[0]["ambiguous"], wl[0]["other_ids"]), (1, True, [1100]))
        csv_rows = (self.tmp / "a" / "report.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(sum(1 for r in csv_rows if r.endswith(",yes")), 1)

    def test_watchlist_file_and_limit(self):
        f = self.tmp / "wl.txt"
        f.write_text("btc  # comment\n\nETH\n", encoding="utf-8")
        self.assertEqual(watch.parse(None, f, 20), ["BTC", "ETH"])
        with self.assertRaises(watch.WatchError):
            watch.parse(",".join(f"S{i}" for i in range(21)), None, 20)


if __name__ == "__main__":
    unittest.main()
