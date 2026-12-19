#!/usr/bin/env bash
set -u; U=${1:?url}
python3 - "$U" <<'PY'
import sys, asyncio
from playwright.async_api import async_playwright
async def m(u):
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        pg = await (await b.new_context()).new_page(); got=[]
        pg.on("dialog", lambda d: (got.append(d.message), asyncio.create_task(d.dismiss())))
        await pg.goto(u, wait_until="load", timeout=45000); await pg.wait_for_timeout(3500)
        print("DIALOG:", got or "tidak ada -> DUGAAN"); await b.close()
asyncio.run(m(sys.argv[1]))
PY
