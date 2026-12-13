"""Contoh plugin: cek apakah host punya halaman login umum."""
import httpx

from darkcode.tools.base import tool


@tool("login_page_probe", "Cari halaman login umum dan kembalikan yang merespons.",
      {"type": "object", "properties": {"base": {"type": "string"}},
       "required": ["base"]}, danger="network", category="plugin")
async def login_page_probe(base: str) -> str:
    paths = ("/login", "/admin", "/wp-login.php", "/signin", "/auth", "/panel")
    hits = []
    async with httpx.AsyncClient(timeout=10, follow_redirects=True) as c:
        for p in paths:
            try:
                r = await c.get(base.rstrip("/") + p)
                if r.status_code < 400 and ("password" in r.text.lower()
                                            or "login" in r.text.lower()):
                    hits.append(f"{r.status_code} {p} ({len(r.content)}b)")
            except Exception:
                continue
    return "\n".join(hits) or "(tidak ada)"