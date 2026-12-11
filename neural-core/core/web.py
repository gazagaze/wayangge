from __future__ import annotations
import html, re
from urllib.parse import parse_qs, quote, unquote, urlparse
import httpx
from . import memory

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

def _clean(s: str) -> str:
    s = re.sub(r"(?is)<(script|style|nav|footer|header|aside).*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n{3,}", "\n\n", s)).strip()

async def search(q: str, n: int = 6) -> list[dict]:
    out = []
    async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                 headers={"User-Agent": UA}) as c:
        for engine, url, data in (
            ("ddg", "https://html.duckduckgo.com/html/", {"q": q}),
            ("lite", "https://lite.duckduckgo.com/lite/", {"q": q}),
        ):
            try:
                r = await c.post(url, data=data) if engine == "ddg" else await c.get(url, params=data)
                for href, title in re.findall(
                        r'<a[^>]+href="([^"]*uddg=[^"]+|https?://[^"]+)"[^>]*>(.*?)</a>',
                        r.text, re.S):
                    if "uddg=" in href:
                        href = unquote(parse_qs(urlparse(href).query).get("uddg", [""])[0])
                    if not href.startswith("http"):
                        continue
                    t = _clean(title)[:160]
                    if t and all(h["url"] != href for h in out):
                        out.append({"url": href, "title": t})
                    if len(out) >= n:
                        return out
            except Exception:
                continue
    return out

async def fetch(url: str) -> dict:
    async with httpx.AsyncClient(timeout=40, follow_redirects=True,
                                 headers={"User-Agent": UA}) as c:
        r = await c.get(url)
        r.raise_for_status()
        ct = r.headers.get("content-type", "")
        if "html" not in ct and "text" not in ct:
            return {"url": url, "title": url, "text": f"(bukan teks: {ct})"}
        title = ""
        m = re.search(r"(?is)<title[^>]*>(.*?)</title>", r.text)
        if m:
            title = _clean(m.group(1))[:200]
        return {"url": str(r.url), "title": title, "text": _clean(r.text)[:60000]}

def chunks(text: str, size: int = 900, overlap: int = 120):
    step = size - overlap
    for i in range(0, max(len(text) - overlap, 1), step):
        piece = text[i:i + size].strip()
        if len(piece) > 200:
            yield piece

async def ingest(url: str, max_chunks: int = 12) -> int:
    page = await fetch(url)
    if page["text"].startswith("(bukan"):
        return 0
    n = 0
    for ch in list(chunks(page["text"]))[:max_chunks]:
        if memory.knowledge_add(page["url"], page["title"], ch):
            n += 1
    return n

async def learn(topic: str, pages: int = 6) -> str:
    hits = await search(topic, pages)
    if not hits:
        return f"tidak ada hasil untuk: {topic}"
    total, ok = 0, []
    for h in hits:
        try:
            got = await ingest(h["url"])
        except Exception:
            got = 0
        if got:
            ok.append(f"{h['url']} ({got})")
            total += got
    memory.growth_log("web", f"{topic} -> {total} chunk dari {len(ok)} url")
    return f"{total} chunk disimpan dari {len(ok)} sumber\n" + "\n".join(ok)
