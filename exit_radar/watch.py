"""Watchlist (≤ watch.max_symbols), last-run state and alert events.

An alert fires only for a watched coin that was also in the previous run's state:
  higher_rate_cell — it moved to a rank x age cell whose published exit rate is higher by more than alert.min_rise_pp;
  left_top_1000    — it is no longer in this listings response (placed in the band just below the listing limit, rate "at least").
A move to a lower-rate cell, or a cell with no published rate, raises nothing.
"""

import json
from pathlib import Path

from . import model


class WatchError(Exception):
    def __init__(self, n, limit):
        super().__init__(f"{n} > {limit}")
        self.n, self.limit = n, limit


def parse(watch=None, file=None, limit=20):
    symbols = []
    if watch:
        symbols += [s for s in watch.replace(" ", ",").split(",")]
    if file and Path(file).exists():
        for line in Path(file).read_text(encoding="utf-8").splitlines():
            symbols.append(line.split("#", 1)[0])
    out = []
    for s in symbols:
        s = s.strip().upper()
        if s and s not in out:
            out.append(s)
    if len(out) > int(limit):
        raise WatchError(len(out), limit)
    return out


def _cell_name(s):
    return f"{s['rank_band']} x {s['age_band']}" if s.get("rank_band") else ""


def _rate(cell):
    return cell["rate"] if cell else None


def snapshot(s):
    """What the state file keeps per watched coin."""
    return {"cmc_id": s["cmc_id"], "rank": s["rank"], "age_months": s["age_months"], "cell": _cell_name(s),
            "rank_band": s["rank_band"], "age_band": s["age_band"], "rate_pct": _rate(s["cell"])}


def resolve(symbols, scored, prev=None):
    """Pick one coin per symbol and mark it watched. A symbol seen in the previous run keeps that coin id when it is still
    listed; otherwise the best (lowest) rank wins and `ambiguous` records that several coins share the symbol."""
    prev_coins = (prev or {}).get("coins", {})
    by_symbol = {}
    for s in scored:
        by_symbol.setdefault(s["symbol"].upper(), []).append(s)
    entries = []
    for sym in symbols:
        cands = sorted(by_symbol.get(sym, []), key=lambda s: s["rank"])
        old_id = (prev_coins.get(sym) or {}).get("cmc_id")
        pick = next((s for s in cands if s["cmc_id"] == old_id), None) or (cands[0] if cands else None)
        e = {"symbol": sym, "found": pick is not None, "ambiguous": len(cands) > 1}
        if pick:
            pick["watched"] = True
            nxt = pick["next_cell"]
            e.update(snapshot(pick), name=pick["name"],
                     ranks_to_next_band=pick["ranks_to_next_band"],
                     next_band_rate_pct=_rate(nxt) if pick["ranks_to_next_band"] is not None else None)
            if e["ambiguous"]:
                e["other_ids"] = [s["cmc_id"] for s in cands if s is not pick]
        entries.append(e)
    return entries


def load_state(path):
    p = Path(path)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save_state(path, run, entries):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    coins = {e["symbol"]: {k: e[k] for k in ("cmc_id", "rank", "age_months", "cell", "rank_band", "age_band", "rate_pct")}
             for e in entries if e["found"]}
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"run": run, "coins": coins}, indent=1) + "\n", encoding="utf-8")
    tmp.replace(p)


def alerts(prev, entries, scored, bands, run_now, listing_limit, min_rise_pp=0.0):
    if not prev:
        return []
    by_id = {s["cmc_id"]: s for s in scored}
    run_before = prev.get("run")
    events = []
    for e in entries:
        old = prev.get("coins", {}).get(e["symbol"])
        if not old:
            continue
        base = {"symbol": e["symbol"], "cmc_id": old["cmc_id"], "from_cell": old["cell"], "from_rate_pct": old["rate_pct"],
                "rank_before": old["rank"], "age_before": old["age_months"], "run_before": run_before, "run_now": run_now}
        now = by_id.get(old["cmc_id"])
        if now is None:  # not in this response at all
            age = old["age_months"] + max(0, model.month_index(run_now) - model.month_index(run_before or run_now))
            rb, ab = bands.rank_band(int(listing_limit) + 1), bands.age_band(age)
            cell = bands.cell(rb, ab)
            events.append(dict(base, to_cell=f"{bands.rank_label(rb)} x {bands.age_label(ab)}" if rb is not None else "",
                               to_rate_pct=_rate(cell), rate_is_lower_bound=True, rank_now=None, age_now=age,
                               kind="left_top_1000"))
            continue
        new_rate, cell_now = _rate(now["cell"]), _cell_name(now)
        if cell_now == old["cell"] or new_rate is None or old["rate_pct"] is None:
            continue
        if new_rate > old["rate_pct"] + float(min_rise_pp):
            events.append(dict(base, to_cell=cell_now, to_rate_pct=new_rate, rank_now=now["rank"],
                               age_now=now["age_months"], kind="higher_rate_cell"))
    return events
