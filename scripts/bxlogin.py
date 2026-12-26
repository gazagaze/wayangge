#!/usr/bin/env python3
"""bxlogin.py <url> <sel-user> <sel-pass> <user> <pass> -> /tmp/wy/bxjar.txt"""
import asyncio
import pathlib
import sys

from playwright.async_api import async_playwright


async def main():
    u, su, sp, nu, np = sys.argv[1:6]
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--ignore-certificate-errors"])
        ctx = await b.new_context(ignore_https_errors=True)
        pg = await ctx.new_page()
        await pg.goto(u, wait_until="networkidle", timeout=45000)
        for sel, val in ((su, nu), (sp, np)):
            s = sel if sel.startswith(("#", ".", "[", "input")) else f"#{sel}"
            try:
                await pg.fill(s, val, timeout=8000)
            except Exception:
                await pg.fill(f"[name='{sel}']", val, timeout=8000)
        for sel in ("#login-button", "button[type=submit]", "input[type=submit]"):
            try:
                await pg.click(sel, timeout=5000); break
            except Exception:
                continue
        await pg.wait_for_timeout(3500)
        jar = pathlib.Path("/tmp/wy/bxjar.txt")
        lines = ["# Netscape HTTP Cookie File"]
        for c in await ctx.cookies():
            lines.append("\t".join([c["domain"], "TRUE" if c["domain"].startswith(".") else "FALSE",
                                    c.get("path", "/"), "TRUE" if c.get("secure") else "FALSE",
                                    str(int(c.get("expires") or 0)), c["name"], c["value"]]))
        jar.write_text("\n".join(lines) + "\n")
        await ctx.storage_state(path="/tmp/wy/bxstate.json")
        print(f"url akhir: {pg.url}")
        print(f"cookie: {len(lines) - 1}")
        await b.close()

asyncio.run(main())
