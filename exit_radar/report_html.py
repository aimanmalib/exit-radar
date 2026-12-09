"""report.html: one self-contained file (inline CSS/JS, no CDN). Text for both languages comes from locales/*.json."""

import json
from pathlib import Path

from . import i18n

TEMPLATE = Path(__file__).resolve().parent / "templates" / "report.html"


def _row(s):
    cell, nxt = s["cell"] or {}, s["next_cell"] or {}
    return {
        "rank": s["rank"], "symbol": s["symbol"], "name": s["name"], "id": s["cmc_id"], "price": s["price_usd"],
        "ch24": s["percent_change_24h"], "ch7": s["percent_change_7d"], "vol": s["volume_24h_usd"],
        "first": s["first_ranked_month"], "age": s["age_months"], "rb": s["rank_band"], "ab": s["age_band"],
        "rbi": s["rank_band_i"] if s["rank_band_i"] is not None else 99, "abi": s["age_band_i"] or 0,
        "rate": cell.get("rate"), "lo": cell.get("low"), "hi": cell.get("high"), "n": cell.get("n"),
        "next": nxt.get("rate"), "toNext": s["ranks_to_next_band"], "w": 1 if s.get("watched") else 0,
    }


def _bands(scored, key, index):
    seen = {}
    for s in scored:
        if s[key]:
            seen[s[key]] = s[index]
    return [k for k, _ in sorted(seen.items(), key=lambda kv: kv[1])]


def render(scored, entries, events, first_run, receipt, source, lang, cfg):
    rep = cfg["report"]
    data = {
        "lang": lang,
        "text": {code: i18n.Text(code).data["report"] for code in i18n.available()},
        "rows": [_row(s) for s in scored],
        "rankBands": _bands(scored, "rank_band", "rank_band_i"),
        "ageBands": _bands(scored, "age_band", "age_band_i"),
        "watch": entries, "alerts": events, "firstRun": bool(first_run),
        "receipt": {k: receipt.get(k) for k in ("method", "url", "http_status", "credit_count", "status_timestamp", "rows",
                                                 "mode")} | {"sha256": receipt.get("sha256") or receipt.get("sha256_recomputed")},
        "source": source, "nearEdge": int(rep["near_edge_ranks"]), "steps": [float(x) for x in rep["rate_steps_pct"]],
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")  # safe inside <script>
    html = TEMPLATE.read_text(encoding="utf-8")
    return (html.replace("__LANG__", lang).replace("__CSV__", rep["csv_name"]).replace("__DATA__", blob))


def write(path, *args, **kw):
    Path(path).write_text(render(*args, **kw), encoding="utf-8")
