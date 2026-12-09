#!/usr/bin/env python3
"""Capture the REAL examples/report.html (sorted by exit rate, 'close to next band' filter on), then build the scenes and
screenshot each at 1920x1080. Chromium via Playwright, no network. Run through ~/ops/autopilot/bin/ujian-pelayar.sh:
  python3 video/alat/tangkap.py"""
import json, os, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright

V = pathlib.Path(__file__).resolve().parent.parent
R = V.parent
cfg = json.load(open(V / "filem.json"))["tangkap"]
PNG = V / "work" / "png"
PNG.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": cfg["viewport"][0], "height": cfg["viewport"][1]}, device_scale_factor=cfg["dsf"])
    ctx.route("http*://**", lambda r: r.abort())  # offline: the report is one self-contained file
    pg = ctx.new_page()
    pg.goto((R / "examples" / "report.html").as_uri())
    pg.wait_for_timeout(500)
    for sel in cfg["tanda"]:
        pg.check(sel)
    print("sort options:", pg.eval_on_selector_all("#f-sort option", "os => os.map(o => o.value)"))
    pg.select_option("#f-sort", cfg["urut"])
    if cfg.get("terbalik"):
        pg.click("#f-rev")
    pg.evaluate("s => document.querySelector(s).scrollIntoView({block: 'start'})", cfg["tatal_ke"])
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(PNG / "report-sorted.png"))
    subprocess.run([sys.executable, str(V / "alat" / "adegan.py")], check=True, cwd=R)
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    for f in sorted((V / "work" / "adegan").glob("*.html")):
        pg.goto(f.as_uri())
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(PNG / (f.stem + ".png")))
        ow = pg.evaluate("document.querySelector('.s').scrollHeight > 1080 || document.documentElement.scrollWidth > 1920")
        print(f.stem, "OVERFLOW" if ow else "ok")
    b.close()
