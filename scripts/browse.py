#!/usr/bin/env python3
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

try:
    from patchright.sync_api import sync_playwright
except ImportError:
    sys.exit("patchright belum ada: .venv/bin/pip install patchright playwright-stealth")
try:
    from playwright_stealth import Stealth
    S = True
except ImportError:
    S = False

url = sys.argv[1]
host = urlparse(url).netloc or "host"
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ.get("WY_T","/tmp/delen"),"bx","dom.html")
prof = f"${WY_T:-/tmp/delen}/bx/profile-{host}"
Path(out).parent.mkdir(parents=True, exist_ok=True)

def run(p):
    ctx = p.chromium.launch_persistent_context(
        prof, headless=False, channel="chromium",
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        viewport={"width": 1440, "height": 900},
        locale="da-DK", timezone_id="Europe/Copenhagen")
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        pg.goto(url, wait_until="domcontentloaded", timeout=90000)
    except Exception as e:
        print(f"goto: {e}", file=sys.stderr)
    for _ in range(20):
        if "captcha-delivery" not in pg.content() and "captcha" not in pg.title().lower():
            break
        time.sleep(3)
    Path(out).write_text(pg.content())
    ctx.storage_state(path=f"${WY_T:-/tmp/delen}/bx/{host}.state.json")
    print(f"{pg.url} -> {out}")
    ctx.close()

if S:
    with Stealth().use_sync(sync_playwright()) as p:
        run(p)
else:
    with sync_playwright() as p:
        run(p)
