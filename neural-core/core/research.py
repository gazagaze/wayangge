from __future__ import annotations
import hashlib, html, re, json
from urllib.parse import urljoin, urlparse
import httpx
from . import memory

def strip_html(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()

def chunks(text: str, size=1500, max_n=40) -> list[str]:
    out, i = [], 0
    while i < len(text) and len(out) < max_n:
        out.append(text[i:i + size])
        i += size
    return out

async def fetch(url: str, p) -> tuple[str, str]:
    async with httpx.AsyncClient(timeout=p.timeout_s, follow_redirects=True) as c:
        r = await c.get(url, headers={"user-agent": "neural-core/1.0"})
        r.raise_for_status()
        raw = r.text[: p.research_max_bytes]
        ctype = r.headers.get("content-type", "")
        return (strip_html(raw) if "html" in ctype else raw), ctype

async def learn(url: str, p, key: str | None = None) -> dict:
    text, ctype = await fetch(url, p)
    if len(text) < 80:
        return {"ok": False, "error": "isi terlalu pendek", "url": url}
    host = urlparse(url).netloc
    k = key or host
    stored = 0
    for i, ch in enumerate(chunks(text, max_n=p.research_max_chunks)):
        if memory.knowledge_add(f"{k}#{i}", ch, url, "web", p.research_confidence):
            stored += 1
    memory.growth_log("learn", f"{url} (+{stored} chunk)")
    return {"ok": True, "url": url, "chunks": stored, "chars": len(text), "ctype": ctype}

async def extract_facts(router, p, url: str, text: str) -> int:
    from .prompts import EXTRACT
    res = await router.call({"fast", "cheap", "any"}, [
        {"role": "system", "content": "Ekstraktor fakta. JSON only."},
        {"role": "user", "content": EXTRACT.format(text=text[:8000])},
    ], max_tokens=1200, temperature=0.1)
    m = re.search(r"\[.*\]", res["text"], re.S)
    if not m:
        return 0
    try:
        items = json.loads(m.group(0))
    except json.JSONDecodeError:
        return 0
    n = 0
    for it in items[:20]:
        if isinstance(it, dict) and it.get("key") and it.get("value"):
            memory.fact_upsert(it["key"], it["value"],
                               float(it.get("confidence", 0.5)) * 0.8, url)
            n += 1
    return n

async def search(q: str, p) -> list[dict]:
    if not p.search_url:
        return []
    async with httpx.AsyncClient(timeout=p.timeout_s, follow_redirects=True) as c:
        r = await c.get(p.search_url + httpx.QueryParams({"q": q})["q"])
        r.raise_for_status()
        try:
            data = r.json()
        except Exception:
            return [{"url": u} for u in re.findall(r"https?://[^\s\"'<>]+", r.text)[:10]]
    out = []
    for it in (data.get("results") or [])[:10]:
        if it.get("url"):
            out.append({"url": it["url"], "title": it.get("title", "")})
    return out

async def crawl(seed: str, p, depth: int = 1, limit: int = 8) -> dict:
    seen, queue, report = set(), [(seed, 0)], []
    while queue and len(seen) < limit:
        url, d = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            r = await learn(url, p)
            report.append(r)
            if d < depth:
                text, _ = await fetch(url, p)
                for link in re.findall(r'href="([^"]+)"', text)[:5]:
                    u = urljoin(url, link)
                    if u.startswith("http") and urlparse(u).netloc == urlparse(seed).netloc:
                        queue.append((u, d + 1))
        except Exception as e:
            report.append({"ok": False, "url": url, "error": str(e)})
    return {"ok": True, "visited": len(seen), "report": report}
