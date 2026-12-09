import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

from exit_radar.report import COLUMNS
from tests.helpers import FIX, TempDirCase, run_cli

ROOT = Path(__file__).resolve().parent.parent


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class TestOffline(TempDirCase, unittest.TestCase):
    def run_fixture(self, *extra):
        return run_cli(["--offline", str(FIX), "--out", str(self.tmp / "o"), *extra], self.env())

    def test_csv_columns_exact_and_rows(self):
        rc, out, err = self.run_fixture("--watch", "BTC,new")
        self.assertEqual(rc, 0, err)
        with open(self.tmp / "o" / "report.csv", encoding="utf-8") as f:
            self.assertEqual(f.readline().strip(), ",".join(COLUMNS))
        rows = {r["symbol"]: r for r in read_csv(self.tmp / "o" / "report.csv")}
        self.assertEqual(len(rows), 8)
        self.assertEqual((rows["BTC"]["age_band"], rows["BTC"]["first_ranked_month"]), ("48+", "2013-05"))
        self.assertEqual((rows["YNG"]["rank_band"], rows["YNG"]["age_band"], rows["YNG"]["ranks_to_next_band"]), ("1-100", "0-11", "1"))
        self.assertEqual((rows["EDG"]["rank_band"], rows["EDG"]["age_band"]), ("101-500", "12-23"))
        self.assertEqual((rows["OLD"]["age_months"], rows["OLD"]["age_band"]), ("47", "24-47"))
        self.assertEqual((rows["FRT"]["age_months"], rows["FRT"]["age_band"], rows["FRT"]["rank_band"]), ("48", "48+", "501-1000"))
        self.assertEqual((rows["NEW"]["first_ranked_month"], rows["NEW"]["age_months"]), ("", "0"))
        self.assertEqual((rows["BTC"]["watched"], rows["NEW"]["watched"], rows["ETH"]["watched"]), ("yes", "yes", "no"))
        # rate columns are numbers that match the published cell
        cd = json.loads((FIX / "aktuari" / "client-data.json").read_text(encoding="utf-8"))
        self.assertEqual(float(rows["YNG"]["exit_rate_12m_pct"]), float(cd["bands"]["cells"]["0,0"][0]))
        self.assertEqual(float(rows["YNG"]["next_band_rate_pct"]), float(cd["bands"]["cells"]["1,0"][0]))
        self.assertIn("Replayed", out)

    def test_receipt_marked_replayed_and_sha_checked(self):
        rc, _, err = self.run_fixture()
        self.assertEqual(rc, 0, err)
        r = json.loads((self.tmp / "o" / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(r["mode"], "replayed")
        self.assertTrue(r["sha256_matches"])

    def test_missing_recording_is_input_error(self):
        rc, _, err = run_cli(["--offline", str(self.tmp / "nothing"), "--out", str(self.tmp / "o")], self.env())
        self.assertEqual(rc, 2)
        self.assertIn("listings.json", err)

    def test_watchlist_over_limit(self):
        syms = ",".join(f"S{i}" for i in range(21))
        rc, _, err = self.run_fixture("--watch", syms)
        self.assertEqual(rc, 2)
        self.assertIn("21", err)

    def test_malay_messages(self):
        rc, out, _ = self.run_fixture("--lang", "ms")
        self.assertEqual(rc, 0)
        self.assertIn("baris ditulis", out)

    def test_module_entry_point(self):
        env = dict(self.env(), PATH="/usr/bin:/bin")
        p = subprocess.run([sys.executable, "-m", "exit_radar", "--offline", str(FIX), "--out", str(self.tmp / "m")],
                           cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue((self.tmp / "m" / "report.csv").exists())


if __name__ == "__main__":
    unittest.main()
