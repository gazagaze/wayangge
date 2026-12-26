#!/usr/bin/env python3
"""bx.py open <url> | fetch <url> [method] [json-headers] [body] | eval <url> <js>"""
import asyncio, hashlib, json, os, pathlib, sys
from playwright.async_api import async_playwright

OUT = pathlib.Path(os.environ.get("WY_T", "/tmp/delen")) / "bx"
OUT.mkdir(parents=True, exist_ok=True)


async def main(a):
    if len(a) < 3:
        print("usage: bx.py <open|fetch|eval> <url> [...]", file=sys.stderr)
        sys.exit(2)
    m, u = a[1], a[2]
    async with async_playwright() as p:
        try:
            b = await p.chromium.launch(channel="chrome", headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage", "--ignore-certificate-errors"])
        except Exception:
            b = await p.chromium.launch(headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage", "--ignore-certificate-errors"])
        ctx = await b.new_context(ignore_https_errors=True)
        pg = await ctx.new_page()
        log = open(OUT / "net.log", "a")

        async def on(r):
            try:
                h = await r.all_headers()
                log.write(f"{r.status} {r.url}\n")
                log.writelines(f"  < {k}: {v}\n" for k, v in h.items())
                if "json" in h.get("content-type", "") and r.status < 400:
                    n = hashlib.md5(r.url.encode()).hexdigest()[:8]
                    (OUT / f"body-{n}.json").write_text(await r.text())
            except Exception:
                pass

        pg.on("response", lambda r: asyncio.create_task(on(r)))
        await pg.goto(u, wait_until="networkidle", timeout=60000)
        await pg.wait_for_timeout(2000)

        if m == "fetch":
            method = a[3] if len(a) > 3 else "GET"
            hdr = json.loads(a[4]) if len(a) > 4 else {}
            body = a[5] if len(a) > 5 else None
            print(json.dumps(await pg.evaluate(
                """async o => { const r = await fetch(o.u,{method:o.m,headers:o.h,body:o.b,credentials:'include'});
                    return {status:r.status, hdr:Object.fromEntries(r.headers), body:(await r.text()).slice(0,5000)}; }""",
                {"u": u, "m": method, "h": hdr, "b": body}), indent=2))
        elif m == "eval":
            if len(a) < 4:
                print("eval butuh <js>", file=sys.stderr)
                sys.exit(2)
            print(json.dumps(await pg.evaluate(a[3])))

        await ctx.storage_state(path=str(OUT / "state.json"))
        (OUT / "dom.html").write_text(await pg.content())
        log.close()
        await b.close()


asyncio.run(main(sys.argv))
