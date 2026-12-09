"""python3 -m exit_radar — one live CoinMarketCap listings call (or a recorded one with --offline), scored by rank band x age.

Exit codes: 0 ok · 2 no key / bad input (no network call made) · 3 alert raised with --fail-on-alert · 4 CoinMarketCap error · 5 exit-rate table unavailable.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from . import aktuari, cmc, config, i18n, model, report, report_html, watch

RC_OK, RC_INPUT, RC_ALERT, RC_CMC, RC_AKTUARI = 0, 2, 3, 4, 5


def _args(argv, t, cfg):
    p = argparse.ArgumentParser(prog="python3 -m exit_radar", description=t.get("cli.description"))
    p.add_argument("--watch", help="comma-separated symbols, e.g. BTC,ETH")
    p.add_argument("--watchlist", help=f"file with one symbol per line (default {cfg['watch']['file']} if present)")
    p.add_argument("--out", help=f"output folder (default {cfg['paths']['out']})")
    p.add_argument("--lang", choices=i18n.available(), help="message language (default en)")
    p.add_argument("--offline", metavar="DIR", help="replay DIR/listings.json + DIR/aktuari/ instead of calling CoinMarketCap")
    p.add_argument("--fail-on-alert", action="store_true", help="exit with code 3 when alerts.json is not empty")
    return p.parse_args(argv)


def _write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None, environ=None, stdout=None, stderr=None):
    environ = os.environ if environ is None else environ
    stdout, stderr = stdout or sys.stdout, stderr or sys.stderr
    cfg = config.load(environ)
    pre = i18n.Text(cfg["lang"])
    a = _args(argv, pre, cfg)
    t = i18n.Text(a.lang or cfg["lang"])
    out = Path(a.out or cfg["paths"]["out"])

    def say(msg, err=False):
        print(msg, file=stderr if err else stdout)

    try:
        wl_file = a.watchlist or (cfg["watch"]["file"] if not a.watch else None)
        watched = list(watch.parse(a.watch, wl_file, cfg["watch"]["max_symbols"]))
    except watch.WatchError as e:
        say(t.get("cli.watch_too_many", n=e.n, max=e.limit), err=True)
        return RC_INPUT

    if a.offline:
        folder = Path(a.offline)
        for need in ("listings.json", "aktuari/client-data.json"):
            if not (folder / need).exists():
                say(t.get("cli.offline_missing", dir=folder, file=need), err=True)
                return RC_INPUT
        try:
            raw, body, receipt = cmc.replay(folder, cfg)
        except cmc.CmcError:
            say(t.get("cli.cmc_bad_body"), err=True)
            return RC_INPUT
        src = aktuari.Source(cfg, offline=folder / "aktuari")
        say(t.get("cli.replayed", dir=folder))
    else:
        key = (environ.get(cfg["cmc"]["key_env"]) or "").strip()
        if not key:
            say(t.get("cli.no_key", env=cfg["cmc"]["key_env"]), err=True)
            return RC_INPUT
        out.mkdir(parents=True, exist_ok=True)
        try:
            raw, body, receipt = cmc.fetch(cfg, key)
        except cmc.CmcError as e:
            if e.kind == "unreachable":
                say(t.get("cli.cmc_unreachable", error=e.detail), err=True)
                return RC_CMC
            _write_json(out / "receipt.json", e.receipt)
            if e.kind == "bad_body":
                say(t.get("cli.cmc_bad_body"), err=True)
            else:
                say(t.get("cli.cmc_http", code=e.receipt["http_status"], detail=f": {e.detail}" if e.detail else "",
                          receipt=out / "receipt.json"), err=True)
            return RC_CMC
        src = aktuari.Source(cfg)

    listing = cmc.rows(body)
    try:
        bands = model.Bands(src.client_data()["bands"])
        life = src.life([r["cmc_id"] for r in listing])
    except (aktuari.AktuariError, OSError, ValueError, KeyError) as e:
        say(t.get("cli.aktuari_unreachable", error=str(e)[:200]), err=True)
        return RC_AKTUARI
    run_month = str(receipt.get("status_timestamp") or receipt.get("called_at"))[:7]
    scored = []
    for r in listing:
        s = model.score(r, life.get(r["cmc_id"]), run_month, bands)
        s["watched"] = False
        scored.append(s)
    scored.sort(key=lambda s: s["rank"])
    state_file = Path(cfg["paths"]["state"]) / cfg["paths"]["state_file"]
    prev = watch.load_state(state_file)
    entries = watch.resolve(watched, scored, prev)
    run_now = str(receipt.get("status_timestamp") or receipt.get("called_at"))
    events = watch.alerts(prev, entries, scored, bands, run_now, cfg["cmc"]["params"]["limit"], cfg["alert"]["min_rise_pp"])

    out.mkdir(parents=True, exist_ok=True)
    receipt["aktuari"] = {"page": src.page_url() if not a.offline else None,
                          "published": src.client_data().get("date"), "stale_cache": src.used_stale}
    _write_json(out / "receipt.json", receipt)
    report.write_csv(out / "report.csv", scored)
    _write_json(out / "watchlist.json", {"run": run_now, "symbols": entries})
    _write_json(out / "alerts.json", events)
    source = {"page": src.page_url(), "published": src.client_data().get("date")}
    report_html.write(out / "report.html", scored, entries, events, prev is None, receipt, source, t.lang, cfg)
    if entries:
        watch.save_state(state_file, run_now, entries)
    if not a.offline:
        rec = out / "recording"
        (rec / "aktuari").mkdir(parents=True, exist_ok=True)
        cmc.write_recording(rec, raw, body)  # listings.json.gz = exact bytes (receipt sha256); listings.json = excerpt
        _write_json(rec / "receipt.json", receipt)
        src.record(rec / "aktuari", life)
    say(t.get("cli.receipt", method=receipt.get("method", "GET"), url=receipt.get("url", ""),
              code=receipt.get("http_status"), credits=receipt.get("credit_count"),
              sha=receipt.get("sha256") or receipt.get("sha256_recomputed", "")))
    say(t.get("cli.wrote", rows=len(scored), out=out))
    missing = [e["symbol"] for e in entries if not e["found"]]
    if missing:
        say(t.get("cli.watch_missing", symbols=", ".join(missing)), err=True)
    for ev in events:
        say(t.get("cli.alert_line", symbol=ev["symbol"], from_cell=ev["from_cell"], from_rate=ev["from_rate_pct"],
                  to_cell=ev["to_cell"], to_rate=ev["to_rate_pct"]))
    say(t.get("cli.alerts", n=len(events), file=out / "alerts.json"))
    return RC_ALERT if events and a.fail_on_alert else RC_OK


if __name__ == "__main__":
    sys.exit(main())
