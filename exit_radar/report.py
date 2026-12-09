"""report.csv (column names are a contract: README, gate and examples read them)."""

import csv

COLUMNS = [
    "rank", "symbol", "name", "cmc_id", "price_usd", "percent_change_24h", "percent_change_7d", "volume_24h_usd",
    "market_cap_usd", "first_ranked_month", "age_months", "rank_band", "age_band", "exit_rate_12m_pct",
    "exit_rate_low95_pct", "exit_rate_high95_pct", "cell_assets", "next_band_rate_pct", "ranks_to_next_band", "watched",
]
TOO_FEW = "too few"  # machine value in the CSV; the HTML shows the localised label


def _n(x):
    if x is None:
        return ""
    if isinstance(x, float):
        return str(int(x)) if x.is_integer() and abs(x) < 1e15 else repr(x)
    return str(x)


def csv_row(s):
    cell, nxt = s["cell"], s["next_cell"]
    has_next = s["ranks_to_next_band"] is not None
    return {
        "rank": s["rank"], "symbol": s["symbol"], "name": s["name"], "cmc_id": s["cmc_id"],
        "price_usd": _n(s["price_usd"]), "percent_change_24h": _n(s["percent_change_24h"]),
        "percent_change_7d": _n(s["percent_change_7d"]), "volume_24h_usd": _n(s["volume_24h_usd"]),
        "market_cap_usd": _n(s["market_cap_usd"]), "first_ranked_month": s["first_ranked_month"],
        "age_months": s["age_months"], "rank_band": s["rank_band"], "age_band": s["age_band"],
        "exit_rate_12m_pct": _n(cell["rate"]) if cell else TOO_FEW,
        "exit_rate_low95_pct": _n(cell["low"]) if cell else "",
        "exit_rate_high95_pct": _n(cell["high"]) if cell else "",
        "cell_assets": cell["n"] if cell and cell["n"] is not None else "",
        "next_band_rate_pct": (_n(nxt["rate"]) if nxt else TOO_FEW) if has_next else "",
        "ranks_to_next_band": s["ranks_to_next_band"] if has_next else "",
        "watched": "yes" if s.get("watched") else "no",
    }


def write_csv(path, scored):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        for s in scored:
            w.writerow(csv_row(s))
