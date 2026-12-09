"""report.html: self-contained, sortable (APG aria-sort), both languages from locales, data embedded safely."""

import json
import re
import shutil
import unittest

from tests.helpers import FIX, TempDirCase, run_cli


def embedded(html):
    m = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))


class TestReportHtml(TempDirCase, unittest.TestCase):
    def build(self, rec=FIX, *extra):
        rc, _, err = run_cli(["--offline", str(rec), "--out", str(self.tmp / "o"), *extra], self.env())
        self.assertEqual(rc, 0, err)
        return (self.tmp / "o" / "report.html").read_text(encoding="utf-8")

    def test_self_contained_sortable_bilingual(self):
        html = self.build(FIX, "--watch", "BTC", "--lang", "ms")
        self.assertIn('aria-sort="ascending"', html)
        self.assertIn('<html lang="ms">', html)
        self.assertIsNone(re.search(r'(src|href)="https?://', html))
        for code in ("en", "ms"):
            loc = json.loads((FIX.parent.parent.parent / "exit_radar" / "locales" / f"{code}.json").read_text(encoding="utf-8"))
            self.assertIn(loc["report"]["tagline"], html)
        d = embedded(html)
        self.assertEqual(len(d["rows"]), 8)
        self.assertEqual(d["rankBands"][0], "1-100")
        self.assertEqual([w["symbol"] for w in d["watch"]], ["BTC"])
        self.assertTrue(d["firstRun"])
        self.assertEqual(d["receipt"]["mode"], "replayed")

    def test_coin_names_cannot_break_out_of_script(self):
        rec = self.tmp / "rec"
        shutil.copytree(FIX, rec)
        body = json.loads((rec / "listings.json").read_text(encoding="utf-8"))
        body["data"][0]["name"] = '</script><img src=x onerror=alert(1)>&'
        (rec / "listings.json").write_text(json.dumps(body), encoding="utf-8")
        html = self.build(rec)
        self.assertNotIn("<img src=x", html)
        self.assertEqual(html.count("</script>"), 2)
        self.assertEqual(embedded(html)["rows"][0]["name"], body["data"][0]["name"])


if __name__ == "__main__":
    unittest.main()
