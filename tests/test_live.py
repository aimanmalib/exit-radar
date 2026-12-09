"""Live path against a local http.server (no real network): key handling, receipt, errors, cache, recording."""

import hashlib
import json
import unittest

from tests.helpers import FIX, KEY, Fake, TempDirCase, run_cli


class TestLive(TempDirCase, unittest.TestCase):
    def live_env(self, fake, key=KEY):
        e = self.env(EXIT_RADAR_CMC_BASE=fake.base, EXIT_RADAR_AKTUARI_BASE=fake.base)
        if key is not None:
            e["CMC_API_KEY"] = key
        return e

    def all_output_text(self, *parts):
        text = "".join(parts)
        for p in (self.tmp / "out").rglob("*"):
            if p.is_file():
                text += p.read_text(encoding="utf-8", errors="replace")
        return text

    def test_one_call_key_in_header_only(self):
        with Fake() as fake:
            rc, out, err = run_cli([], self.live_env(fake))
        self.assertEqual(rc, 0, err)
        calls = fake.paths("/v1/")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["headers"].get("x-cmc_pro_api_key"), KEY)
        self.assertIn("limit=1000", calls[0]["path"])
        self.assertNotIn(KEY, calls[0]["path"])
        self.assertNotIn(KEY, self.all_output_text(out, err))

    def test_receipt_hashes_received_bytes(self):
        with Fake() as fake:
            rc, _, err = run_cli([], self.live_env(fake))
            served = fake.cmc_body
        self.assertEqual(rc, 0, err)
        r = json.loads((self.tmp / "out" / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(r["sha256"], hashlib.sha256(served).hexdigest())
        self.assertEqual((r["http_status"], r["credit_count"], r["rows"], r["mode"]), (200, 5, 8, "live"))
        self.assertIn("$CMC_API_KEY", r["curl"])
        self.assertIn("listings/latest", r["url"])
        self.assertEqual((self.tmp / "out" / "recording" / "listings.json").read_bytes(), served)

    def test_no_key_makes_no_connection(self):
        with Fake() as fake:
            rc, _, err = run_cli([], self.live_env(fake, key=None))
        self.assertEqual(rc, 2)
        self.assertIn("CMC_API_KEY", err)
        self.assertEqual(fake.requests, [])

    def test_http_errors_are_clear_and_keep_a_receipt(self):
        for code, msg in ((401, "This API Key is invalid."), (429, "You've exceeded your API Key's HTTP request rate limit.")):
            with self.subTest(code=code), Fake() as fake:
                fake.cmc_error(code, msg + " " + KEY)
                rc, out, err = run_cli([], self.live_env(fake))
                self.assertEqual(rc, 4)
                self.assertIn(f"HTTP {code}", err)
                self.assertIn(msg, err)
                r = json.loads((self.tmp / "out" / "receipt.json").read_text(encoding="utf-8"))
                self.assertEqual(r["http_status"], code)
                self.assertNotIn(KEY, self.all_output_text(out, err))
                self.assertEqual(fake.paths("/aset/"), [])

    def test_table_cached_between_runs(self):
        with Fake() as fake:
            self.assertEqual(run_cli([], self.live_env(fake))[0], 0)
            self.assertEqual(run_cli([], self.live_env(fake))[0], 0)
            self.assertEqual(len(fake.paths("/aset/")), 1)
            self.assertEqual(len(fake.paths("/indeks/hayat/")), 2)  # buckets 0 and 2, fetched once each
            self.assertEqual(len(fake.paths("/v1/")), 2)

    def test_table_unreachable_without_cache(self):
        with Fake() as fake:
            fake.page_status = 503
            rc, _, err = run_cli([], self.live_env(fake))
        self.assertEqual(rc, 5)
        self.assertIn("503", err)

    def test_stale_cache_used_when_site_down(self):
        cfg_env = None
        with Fake() as fake:
            cfg_env = self.live_env(fake)
            self.assertEqual(run_cli([], cfg_env)[0], 0)
        cache = self.tmp / "cache" / "client-data.json"
        d = json.loads(cache.read_text(encoding="utf-8"))
        d["fetched_at"] = 0
        cache.write_text(json.dumps(d), encoding="utf-8")
        with Fake() as fake:
            fake.page_status = 503
            rc, _, err = run_cli([], self.live_env(fake))
        self.assertEqual(rc, 0, err)
        r = json.loads((self.tmp / "out" / "receipt.json").read_text(encoding="utf-8"))
        self.assertTrue(r["aktuari"]["stale_cache"])

    def test_recording_replays_offline_to_same_csv(self):
        with Fake() as fake:
            self.assertEqual(run_cli([], self.live_env(fake))[0], 0)
        live_csv = (self.tmp / "out" / "report.csv").read_text(encoding="utf-8")
        rc, _, err = run_cli(["--offline", str(self.tmp / "out" / "recording"), "--out", str(self.tmp / "replay")], self.env())
        self.assertEqual(rc, 0, err)
        self.assertEqual((self.tmp / "replay" / "report.csv").read_text(encoding="utf-8"), live_csv)
        r = json.loads((self.tmp / "replay" / "receipt.json").read_text(encoding="utf-8"))
        self.assertTrue(r["sha256_matches"])


if __name__ == "__main__":
    unittest.main()
