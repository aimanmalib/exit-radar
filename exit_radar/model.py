"""Place a coin in a published rank band x ranking-age band cell. Band edges come from the data (`bands.ranks`, `bands.ages`)."""

import bisect


def num(text):
    """Published numbers are formatted text ("3,520", "4.8", "14"). None/"" -> None."""
    if text is None or text == "":
        return None
    if isinstance(text, (int, float)):
        return float(text)
    return float(str(text).replace(",", "").replace(" ", "").strip())


def month_index(ym):
    y, m = str(ym)[:7].split("-")
    return int(y) * 12 + int(m) - 1


def age_months(first_month, run_month):
    """Whole months since the first month the coin held a monthly rank (0 when first ranked this month)."""
    return max(0, month_index(run_month) - month_index(first_month))


class Bands:
    def __init__(self, bands):
        self.ranks = [int(x) for x in bands["ranks"]]
        self.ages = [int(x) for x in bands["ages"]]
        self.window = int(bands.get("window", 12))
        self.cells = bands.get("cells") or {}

    @staticmethod
    def _band(edges, value):
        if value < edges[0]:
            return None
        return bisect.bisect_right(edges, value) - 1

    def rank_band(self, rank):
        return self._band(self.ranks, int(rank))

    def age_band(self, age):
        return self._band(self.ages, int(age))

    @staticmethod
    def _label(edges, i, open_suffix="+"):
        lo = edges[i]
        if i + 1 < len(edges):
            return f"{lo}-{edges[i + 1] - 1}"
        return f"{lo}{open_suffix}"

    def rank_label(self, i):
        return self._label(self.ranks, i)

    def age_label(self, i):
        return self._label(self.ages, i)

    def cell(self, rb, ab):
        """{'rate','low','high','n'} as floats/ints, or None when the site publishes no rate (too few assets)."""
        if rb is None or ab is None:
            return None
        c = self.cells.get(f"{rb},{ab}")
        if not c:
            return None
        n = num(c[3]) if len(c) > 3 else None
        return {"rate": num(c[0]), "low": num(c[1]), "high": num(c[2]), "n": int(n) if n is not None else None}

    def next_band(self, rank, rb, ab):
        """(cell of the next rank band down at the same age, ranks until crossing into it); (None, None) in the last band."""
        if rb is None or rb + 1 >= len(self.ranks):
            return None, None
        return self.cell(rb + 1, ab), self.ranks[rb + 1] - int(rank)


def score(row, life_row, run_month, bands):
    """Add first_ranked_month, age_months, band indexes/labels and the cell to one listings row (new dict)."""
    out = dict(row)
    if life_row:
        out["first_ranked_month"] = life_row[1]
        out["age_months"] = age_months(life_row[1], run_month)
        out["in_life_index"] = True
    else:  # never held a monthly rank yet: youngest age band
        out["first_ranked_month"] = ""
        out["age_months"] = 0
        out["in_life_index"] = False
    rb = bands.rank_band(out["rank"])
    ab = bands.age_band(out["age_months"])
    out["rank_band_i"], out["age_band_i"] = rb, ab
    out["rank_band"] = bands.rank_label(rb) if rb is not None else ""
    out["age_band"] = bands.age_label(ab) if ab is not None else ""
    out["cell"] = bands.cell(rb, ab)
    out["next_cell"], out["ranks_to_next_band"] = bands.next_band(out["rank"], rb, ab)
    return out
