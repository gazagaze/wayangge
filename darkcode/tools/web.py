from __future__ import annotations

import re

import httpx

from darkcode.tools.base import get_ctx, tool

UA = "Mozilla/5.0 (compatible; DarkCode/0.1)"


@tool("fetch_url", "Ambil URL dan kembalikan teks (HTML dibersihkan).",
      {"type": "object", "properties": {
          "url": {"type": "string"}, "raw": {"type": "boolean"}},
       "required": ["url"]}, danger="network", category="web")
async def fetch_url(url: str, raw: bool = False) -> str:
    ctx = get_ctx()
    async with httpx.AsyncClient(follow_redirects=True, verify=ctx.cfg.verify_tls,
                                 timeout=30, headers={"User-Agent": UA}) as c:
        r = await c.get(url)
    body = r.text
    if raw:
        return f"HTTP {r.status_code}\n{body}"
    body = re.sub(r"(?is)<(script|style).*?</\1>", " ", body)
    body = re.sub(r"(?s)<[^>]+>", " ", body)
    body = re.sub(r"[ \t]+", " ", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return f"HTTP {r.status_code} {r.headers.get('content-type', '')}\n{body.strip()[:20000]}"


@tool("web_search", "Cari web via DuckDuckGo HTML.",
      {"type": "object", "properties": {"query": {"type": "string"}},
       "required": ["query"]}, danger="network", category="web")
async def web_search(query: str) -> str:
    async with httpx.AsyncClient(follow_redirects=True, timeout=30,
                                 headers={"User-Agent": UA}) as c:
        r = await c.post("https://html.duckduckgo.com/html/", data={"q": query})
    items = re.findall(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.DOTALL)
    out = []
    for url, title in items[:15]:
        clean = re.sub(r"<[^>]+>", "", title).strip()
        out.append(f"- {clean}\n  {url}")
    return "\n".join(out) or "(tidak ada hasil)"