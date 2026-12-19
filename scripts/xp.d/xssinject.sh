#!/usr/bin/env bash
set -u; U=${1:?url-dengan-FUZZ}
bash scripts/inject.sh "$U" xss -r >/dev/null 2>&1
[ -s ${WY_LOOT:-${WY_T:-/tmp/delen}/loot}/*.hit ] || { echo "tidak ada pantulan mentah"; exit 1; }
H=$(ls -t ${WY_LOOT:-${WY_T:-/tmp/delen}/loot}/*.hit | head -1)
while read -r X; do
  R=$(python3 - "$X" <<'PY'
import sys, asyncio
from playwright.async_api import async_playwright
async def m(u):
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        pg = await (await b.new_context(ignore_https_errors=True)).new_page(); g=[]
        pg.on("dialog", lambda d: (g.append(d.message), asyncio.create_task(d.dismiss())))
        try: await pg.goto(u, wait_until="load", timeout=40000)
        except Exception: pass
        await pg.wait_for_timeout(3000); print("EXEC" if g else "PANTAUL")
        await b.close()
asyncio.run(m(sys.argv[1]))
PY
)
  printf '%-9s %s\n' "$R" "$X"
done < "$H"
