"""One live CoinMarketCap GET /v1/cryptocurrency/listings/latest call, with a receipt.

The key is read from the environment variable named in config (cmc.key_env) and sent only as a request header.
It never appears in the receipt, the report or any message: the receipt's curl line names the variable, not its value.
"""

import gzip
import hashlib
import json
import urllib.parse
from datetime import datetime, timezone

from . import net


class CmcError(Exception):
    def __init__(self, kind, receipt=None, detail=""):
        super().__init__(kind)
        self.kind, self.receipt, self.detail = kind, receipt, detail


def url(cfg):
    c = cfg["cmc"]
    return c["base"].rstrip("/") + c["endpoint"] + "?" + urllib.parse.urlencode(c["params"])


def _receipt(cfg, u, code, raw, elapsed, body, mode):
    c = cfg["cmc"]
    status = (body or {}).get("status") or {}
    data = (body or {}).get("data")
    return {
        "mode": mode,
        "method": "GET",
        "url": u,
        "curl": f"curl -sS -H \"{c['key_header']}: ${c['key_env']}\" -H 'Accept: application/json' '{u}'",
        "http_status": code,
        "credit_count": status.get("credit_count"),
        "status_timestamp": status.get("timestamp"),
        "error_code": status.get("error_code"),
        "elapsed_ms": elapsed,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "rows": len(data) if isinstance(data, list) else 0,
        "called_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def _parse(raw):
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return body if isinstance(body, dict) else None


def fetch(cfg, key):
    """Live call. Returns (raw_bytes, body, receipt). Raises CmcError on transport failure or non-200."""
    c = cfg["cmc"]
    u = url(cfg)
    headers = {c["key_header"]: key, "Accept": "application/json", "User-Agent": cfg["http"]["user_agent"]}
    try:
        code, raw, elapsed = net.get(u, headers, float(c["timeout_seconds"]), int(c["max_bytes"]))
    except (OSError, net.TooLarge) as e:  # URLError is an OSError
        raise CmcError("unreachable", detail=type(e).__name__) from None
    body = _parse(raw)
    receipt = _receipt(cfg, u, code, raw, elapsed, body, "live")
    msg = str(((body or {}).get("status") or {}).get("error_message") or "")
    if key:
        msg = msg.replace(key, "***")
    receipt["error_message"] = msg or None
    if code != 200:
        raise CmcError("http", receipt, msg)
    if not isinstance((body or {}).get("data"), list):
        raise CmcError("bad_body", receipt)
    return raw, body, receipt


# Fields of each listings row that the report reads; the readable excerpt keeps only these (docs/decisions/0003).
EXCERPT_FIELDS = ("id", "name", "symbol", "slug", "cmc_rank", "date_added", "last_updated")
EXCERPT_QUOTE = ("price", "volume_24h", "percent_change_24h", "percent_change_7d", "market_cap", "last_updated")


def excerpt(body):
    """Readable copy of a response: status + the fields Exit Radar uses (no platform/contract addresses)."""
    data = []
    for d in body.get("data") or []:
        row = {k: d.get(k) for k in EXCERPT_FIELDS if k in d}
        q = ((d.get("quote") or {}).get("USD")) or {}
        row["quote"] = {"USD": {k: q.get(k) for k in EXCERPT_QUOTE if k in q}}
        data.append(row)
    return {"status": body.get("status"), "data": data}


def write_recording(folder, raw, body):
    """listings.json.gz = exact bytes received (sha256 in the receipt matches after gunzip); listings.json = excerpt."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "listings.json.gz").write_bytes(gzip.compress(raw, 9, mtime=0))
    (folder / "listings.json").write_text(json.dumps(excerpt(body), ensure_ascii=False, separators=(",", ":")),
                                         encoding="utf-8")


def replay(folder, cfg=None):
    """Recorded run: folder/listings.json.gz (exact bytes as received) or, failing that, folder/listings.json,
    + optional folder/receipt.json. sha256_matches is only true for the exact bytes."""
    gz = folder / "listings.json.gz"
    source = gz if gz.exists() else folder / "listings.json"
    raw = gzip.decompress(gz.read_bytes()) if gz.exists() else source.read_bytes()
    body = _parse(raw)
    if not isinstance((body or {}).get("data"), list):
        raise CmcError("bad_body")
    rp = folder / "receipt.json"
    receipt = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {}
    sha = hashlib.sha256(raw).hexdigest()
    receipt.update({
        "mode": "replayed",
        "replayed_from": str(folder),
        "replayed_file": source.name,
        "sha256_recomputed": sha,
        "sha256_matches": receipt.get("sha256") == sha if receipt.get("sha256") else None,
    })
    receipt.setdefault("method", "GET")
    if cfg:
        receipt.setdefault("url", url(cfg))
    receipt.setdefault("rows", len(body["data"]))
    receipt.setdefault("status_timestamp", (body.get("status") or {}).get("timestamp"))
    return raw, body, receipt


def rows(body):
    """Flatten listings data into the fields the report needs."""
    out = []
    for d in body.get("data") or []:
        q = ((d.get("quote") or {}).get("USD")) or {}
        out.append({
            "rank": d.get("cmc_rank"),
            "symbol": d.get("symbol") or "",
            "name": d.get("name") or "",
            "cmc_id": d.get("id"),
            "price_usd": q.get("price"),
            "percent_change_24h": q.get("percent_change_24h"),
            "percent_change_7d": q.get("percent_change_7d"),
            "volume_24h_usd": q.get("volume_24h"),
            "market_cap_usd": q.get("market_cap"),
        })
    return [r for r in out if isinstance(r["rank"], int) and isinstance(r["cmc_id"], int)]
