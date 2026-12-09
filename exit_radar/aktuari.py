"""Read the rank-band exit-rate table and ranking ages that the public Aktuari site publishes.

Source: the `<script class="client-data">` JSON on the site's /aset/ page (keys `bands`, `life`, `bucket`, `date`) and the
life-index buckets it points to (`life.index`, one file per `bucket` ids). Exit Radar reads these; it does not recompute them.
Live mode caches both under the cache folder; offline mode reads a recorded folder (client-data.json + hayat/<b>.json).
"""

import json
import re
import time
import urllib.parse
from pathlib import Path

from . import net

KEEP = ("bands", "life", "bucket", "date")


class AktuariError(Exception):
    pass


def parse_page(html, cls):
    m = re.search(r'<script\b[^>]*\bclass="' + re.escape(cls) + r'"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise AktuariError(f"no <script class=\"{cls}\"> on the page")
    data = json.loads(m.group(1))
    missing = [k for k in KEEP if k not in data]
    if missing:
        raise AktuariError(f"client-data has no {', '.join(missing)}")
    return slim(data)


def slim(data):
    out = {k: data[k] for k in KEEP}
    out["life"] = {k: v for k, v in data["life"].items() if k != "years"}
    return out


def _row(r):
    return [r[0], r[1], r[2], r[3], r[4], r[5] if len(r) > 5 else 0]


class Source:
    """mode 'live' (cfg + cache folder) or 'offline' (recorded folder)."""

    def __init__(self, cfg, offline=None):
        self.cfg = cfg
        self.offline = Path(offline) if offline else None
        self.cache = Path(cfg["paths"]["cache"])
        self._cd = None
        self.used_stale = False

    # -- helpers -------------------------------------------------------
    def _get(self, path):
        a = self.cfg["aktuari"]
        u = a["base"].rstrip("/") + path
        code, raw, _ = net.get(u, {"User-Agent": self.cfg["http"]["user_agent"]}, float(a["timeout_seconds"]),
                               int(a["max_bytes"]))
        return code, raw

    def page_url(self):
        return self.cfg["aktuari"]["base"].rstrip("/") + self.cfg["aktuari"]["page"]

    # -- client-data ----------------------------------------------------
    def client_data(self):
        if self._cd is not None:
            return self._cd
        if self.offline:
            f = self.offline / "client-data.json"
            if not f.exists():
                raise AktuariError(f"{f} is missing")
            self._cd = json.loads(f.read_text(encoding="utf-8"))
            return self._cd
        cf = self.cache / "client-data.json"
        ttl = float(self.cfg["aktuari"]["page_ttl_hours"]) * 3600
        cached = None
        if cf.exists():
            cached = json.loads(cf.read_text(encoding="utf-8"))
            if time.time() - cached.get("fetched_at", 0) < ttl:
                self._cd = cached["data"]
                return self._cd
        try:
            code, raw = self._get(self.cfg["aktuari"]["page"])
            if code != 200:
                raise AktuariError(f"HTTP {code} from {self.page_url()}")
            data = parse_page(raw.decode("utf-8"), self.cfg["aktuari"]["client_data_class"])
        except (OSError, net.TooLarge, AktuariError, ValueError) as e:
            if cached:
                self.used_stale = True
                self._cd = cached["data"]
                return self._cd
            raise AktuariError(str(e)) from None
        cf.parent.mkdir(parents=True, exist_ok=True)
        cf.write_text(json.dumps({"fetched_at": time.time(), "data": data}), encoding="utf-8")
        self._cd = data
        return data

    # -- life index -------------------------------------------------------
    def _bucket_path(self):
        tmpl = self.client_data()["life"]["index"]
        path, _, query = tmpl.partition("?")
        version = urllib.parse.parse_qs(query).get("v", ["0"])[0]
        return path, query, re.sub(r"[^0-9A-Za-z_-]", "", version) or "0"

    def _bucket(self, b):
        if self.offline:
            f = self.offline / "hayat" / f"{b}.json"
            return json.loads(f.read_text(encoding="utf-8")).get("rows", []) if f.exists() else []
        path, query, version = self._bucket_path()
        cf = self.cache / "hayat" / version / f"{b}.json"
        if cf.exists():  # bucket files are versioned by ?v=, so a cached copy never goes stale
            return json.loads(cf.read_text(encoding="utf-8"))["rows"]
        try:
            code, raw = self._get(path.replace("{bucket}", str(b)) + ("?" + query if query else ""))
        except (OSError, net.TooLarge) as e:
            raise AktuariError(f"life index bucket {b}: {type(e).__name__}") from None
        if code == 404:
            rows = []  # no bucket file = no id in this range has ever held a monthly rank
        elif code != 200:
            raise AktuariError(f"life index bucket {b}: HTTP {code}")
        else:
            rows = [_row(r) for r in json.loads(raw.decode("utf-8")).get("rows", [])]
        cf.parent.mkdir(parents=True, exist_ok=True)
        cf.write_text(json.dumps({"rows": rows}), encoding="utf-8")
        return rows

    def life(self, ids):
        """{id: [id, first 'YYYY-MM', last 'YYYY-MM', months_ranked, 'now'|'gone', flag]} for ids found in the index."""
        size = int(self.client_data()["bucket"])
        want = set(ids)
        out = {}
        for b in sorted({i // size for i in want}):
            for r in self._bucket(b):
                if r[0] in want:
                    out[r[0]] = _row(r)
        return out

    # -- recording ----------------------------------------------------------
    def record(self, folder, life_rows):
        """Write what this run used, so `--offline folder/..` replays it: client-data.json + hayat/<b>.json (used rows)."""
        folder = Path(folder)
        (folder / "hayat").mkdir(parents=True, exist_ok=True)
        cd = self.client_data()
        (folder / "client-data.json").write_text(json.dumps(cd, ensure_ascii=False, indent=1), encoding="utf-8")
        size = int(cd["bucket"])
        buckets = {}
        for r in sorted(life_rows.values()):
            buckets.setdefault(r[0] // size, []).append(r)
        for b, rows in buckets.items():
            (folder / "hayat" / f"{b}.json").write_text(json.dumps({"rows": rows}, separators=(",", ":")), encoding="utf-8")
