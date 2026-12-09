#!/usr/bin/env python3
"""Build the video scenes (1920x1080 HTML) from the repo's REAL files: examples/ (live run 2), the offline replay's
stdout, video/skrip.json captions and the report.html captures. Nothing is typed by hand except layout.
  python3 video/alat/adegan.py   (after video/alat/tangkap.py has written work/png/report-*.png)"""
import csv, html, json, os, subprocess, sys, tempfile

V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.dirname(V)
OUT = os.path.join(V, "work", "adegan")
gaya = json.load(open(os.path.join(V, "filem.json")))["gaya"]
skrip = {b["id"]: b["sari"] for b in json.load(open(os.path.join(V, "skrip.json")))["baris"]}
e = html.escape


def ex(n):
    return json.load(open(os.path.join(R, "examples", n), encoding="utf-8"))


rec, alerts = ex("receipt.json"), ex("alerts.json")
rows = {r["symbol"]: r for r in csv.DictReader(open(os.path.join(R, "examples", "report.csv"), encoding="utf-8"))}
CMD = ["python3", "-m", "exit_radar", "--offline", "examples/offline", "--watchlist", "examples/watchlist.txt"]
with tempfile.TemporaryDirectory() as t:
    run = subprocess.run(CMD + ["--out", os.path.join(t, "o")], cwd=R, capture_output=True, text=True,
                         env=dict(os.environ, EXIT_RADAR_CACHE=os.path.join(t, "c")))
if run.returncode:
    sys.exit("offline replay failed: %s" % run.stderr[-300:])
stdout = (run.stdout + run.stderr).replace(t, "/tmp/run").replace("/tmp/run/o", "out/demo")
tokens = ":root{%s}" % "".join("--%s:%s;" % kv for kv in gaya.items())
CSS = tokens + """*{margin:0;box-sizing:border-box}html,body{width:1920px;height:1080px;overflow:hidden;background:var(--bg);
color:var(--ink);font-family:var(--font)}.s{position:absolute;inset:0;padding:110px 140px 220px;display:flex;flex-direction:column;
justify-content:center;gap:36px}.k{font:700 34px/1 var(--mono);color:var(--accent);letter-spacing:.04em;text-transform:uppercase}
h1{font:800 104px/1.05 var(--font);letter-spacing:-.02em}h2{font:750 64px/1.1 var(--font)}p{font:500 40px/1.35 var(--font);color:var(--muted)}
.term{background:var(--term);color:var(--term-ink);border-radius:18px;padding:40px 48px;font:500 30px/1.5 var(--mono);white-space:pre-wrap;
word-break:break-all}.term b{color:var(--term-cmd);font-weight:600}.cap{position:absolute;left:0;right:0;bottom:56px;text-align:center}
.cap span{display:inline-block;max-width:1640px;font:600 40px/1.3 var(--font);color:#fff;background:rgba(10,12,15,.86);padding:12px 28px;
border-radius:12px}table{border-collapse:collapse;font:500 36px/1.3 var(--font)}td,th{padding:18px 30px;border-bottom:2px solid var(--line);
text-align:left}th{font-size:28px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}.big{font:800 96px/1 var(--font);color:var(--accent)}
.hi{color:var(--down)}.shot{width:1520px;height:884px;margin-top:-60px;border-radius:14px;box-shadow:0 8px 40px rgba(16,24,40,.18);align-self:center}
.row{display:flex;gap:56px}.stat{flex:1;background:var(--surface);border-radius:18px;padding:40px;box-shadow:0 2px 8px rgba(16,24,40,.08)}
.stat p{font-size:34px;margin-top:14px}.stat .big{font-size:84px;white-space:nowrap}"""


def page(i, body):
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><style>%s</style></head><body><div class="s">%s</div>'
           '<div class="cap"><span>%s</span></div></body></html>') % (CSS, body, e(skrip[i]))
    open(os.path.join(OUT, i + ".html"), "w", encoding="utf-8").write(doc)


def cell(sym):
    r = rows[sym]
    return "#%s · %s months · %s%%" % (r["rank"], r["age_months"], r["exit_rate_12m_pct"])


os.makedirs(OUT, exist_ok=True)
tr = rows["TRUMP"]
page("hook", '<div class="k">CoinMarketCap rank</div><h1>#98 → #104</h1><p>Looks like noise.</p>')
page("history", '<div class="k">Coins ranked 12–23 months · share that left the ranking within 12 months</div>'
     '<table><tr><th>Rank band</th><th>Exit rate</th></tr><tr><td>#1–100</td><td class="big">%s%%</td></tr>'
     '<tr><td>#101–500</td><td class="big hi">%s%%</td></tr></table><p>Published table: aktuari.sasateguh.com, %s</p>'
     % (e(tr["exit_rate_12m_pct"]), e(tr["next_band_rate_pct"]), e(rec["aktuari"]["published"])))
page("intro", '<div class="k">Markets and Trading Tools</div><h1>Exit Radar</h1><p>Python 3.10+, standard library only. '
     'One CoinMarketCap call per run.</p>')
page("run", '<div class="term"><b>$ %s</b>\n%s</div>' % (e(" ".join(CMD)), e(stdout.strip())))
page("join", '<div class="k">examples/report.csv · watched coins near a band edge</div><table><tr><th>Coin</th><th>Rank</th>'
     '<th>Age</th><th>Cell</th><th>Exit rate 12m</th><th>Ranks to next band</th></tr>%s</table>' % "".join(
         '<tr><td>%s</td><td>#%s</td><td>%s mo</td><td>%s × %s</td><td>%s%%</td><td>%s → %s%%</td></tr>' % tuple(
             e(rows[s][k]) for k in ("symbol", "rank", "age_months", "rank_band", "age_band", "exit_rate_12m_pct",
                                     "ranks_to_next_band", "next_band_rate_pct")) for s in ("TRUMP", "FF", "BTC")))
page("report", '<img class="shot" src="../png/report-sorted.png" alt="">')
a = alerts[0]
page("alerts", '<div class="term"><b>$ cat examples/alerts.json</b>\n%s\n\n<b>$ python3 -m exit_radar --watchlist '
     'examples/watchlist.txt --fail-on-alert</b>\n# exit code 3 when alerts.json is not empty</div>' % e(json.dumps(
         {k: a[k] for k in ("symbol", "kind", "rank_before", "from_cell", "from_rate_pct", "to_cell", "to_rate_pct")}, indent=1)))
page("receipt", '<div class="term"><b>$ cat examples/receipt.json</b>\n%s</div>' % e(json.dumps(
    {k: rec[k] for k in ("method", "url", "http_status", "credit_count", "elapsed_ms", "bytes", "rows", "sha256")}, indent=1)))
page("praise", '<div class="k">One call to the CoinMarketCap API</div><div class="row">%s</div>' % "".join(
    '<div class="stat"><div class="big">%s</div><p>%s</p></div>' % (e(v), e(l)) for v, l in (
        ("{:,}".format(rec["rows"]), "coins, one request"), ("%d ms" % rec["elapsed_ms"], "response time"),
        (str(rec["credit_count"]), "API credits"), (str(rec["http_status"]), "HTTP status"))))
page("close", '<h1>Exit Radar</h1><p>Base rates, not a forecast or advice.</p>'
     '<div class="k" style="text-transform:none">github.com/aimanmalib/exit-radar</div>')
print("scenes:", ", ".join(sorted(os.listdir(OUT))))
