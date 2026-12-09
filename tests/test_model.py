import json
import unittest

from exit_radar import model
from tests.helpers import FIX

BANDS = json.loads((FIX / "aktuari" / "client-data.json").read_text(encoding="utf-8"))["bands"]


class TestNumbers(unittest.TestCase):
    def test_published_text_numbers(self):
        self.assertEqual(model.num("3,520"), 3520.0)
        self.assertEqual(model.num("4.8"), 4.8)
        self.assertEqual(model.num("14"), 14.0)
        self.assertIsNone(model.num(""))
        self.assertIsNone(model.num(None))

    def test_age_months(self):
        self.assertEqual(model.age_months("2013-05", "2026-12"), 163)
        self.assertEqual(model.age_months("2026-12", "2026-12"), 0)
        self.assertEqual(model.age_months("2027-01", "2026-12"), 0)


class TestBands(unittest.TestCase):
    def setUp(self):
        self.b = model.Bands(BANDS)

    def test_edges_come_from_data(self):
        self.assertEqual(self.b.ranks, [int(x) for x in BANDS["ranks"]])
        self.assertEqual(self.b.ages, [int(x) for x in BANDS["ages"]])

    def test_rank_band_edges(self):
        for rank, want in ((1, 0), (100, 0), (101, 1), (500, 1), (501, 2), (1000, 2), (1001, 3)):
            self.assertEqual(self.b.rank_band(rank), want, rank)
        self.assertEqual(self.b.rank_band(10 ** 6), len(self.b.ranks) - 1)

    def test_age_band_edges(self):
        for age, want in ((0, 0), (11, 0), (12, 1), (23, 1), (24, 2), (47, 2), (48, 3), (163, 3)):
            self.assertEqual(self.b.age_band(age), want, age)

    def test_labels(self):
        self.assertEqual(self.b.rank_label(0), "1-100")
        self.assertEqual(self.b.rank_label(len(self.b.ranks) - 1), f"{self.b.ranks[-1]}+")
        self.assertEqual(self.b.age_label(3), "48+")

    def test_cell_values_parsed(self):
        c = self.b.cell(1, 0)
        raw = BANDS["cells"]["1,0"]
        self.assertEqual(c["rate"], model.num(raw[0]))
        self.assertEqual(c["n"], int(model.num(raw[3])))

    def test_missing_cell_is_too_few(self):
        bands = dict(BANDS, cells={k: v for k, v in BANDS["cells"].items() if k != "0,3"})
        self.assertIsNone(model.Bands(bands).cell(0, 3))

    def test_next_band(self):
        cell, gap = self.b.next_band(98, 0, 0)
        self.assertEqual(gap, 3)
        self.assertEqual(cell, self.b.cell(1, 0))
        self.assertEqual(self.b.next_band(6000, len(self.b.ranks) - 1, 0), (None, None))


class TestScore(unittest.TestCase):
    def setUp(self):
        self.b = model.Bands(BANDS)
        self.row = {"rank": 100, "symbol": "X", "name": "X", "cmc_id": 7}

    def test_never_ranked_monthly_is_youngest_band(self):
        s = model.score(self.row, None, "2026-12", self.b)
        self.assertEqual((s["first_ranked_month"], s["age_months"], s["age_band_i"]), ("", 0, 0))
        self.assertFalse(s["in_life_index"])

    def test_first_snapshot_coin_gets_oldest_band(self):
        s = model.score(dict(self.row, rank=1), [1, "2013-05", "2026-12", 164, "now", 1], "2026-12", self.b)
        self.assertEqual(s["age_band"], "48+")
        self.assertIsNotNone(s["cell"])


if __name__ == "__main__":
    unittest.main()
