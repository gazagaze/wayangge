from __future__ import annotations
import asyncio, os
import httpx
from . import memory

def secret() -> str:
    return os.environ.get("CORE_TOKEN", "")

def me() -> dict:
    return {"id": memory.node_id(),
            "url": os.environ.get("CORE_URL", "http://127.0.0.1:8787"),
            "name": os.environ.get("CORE_NAME", "node")}

async def announce(target_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(f"{target_url.rstrip('/')}/nodes/announce",
                             json=me(), headers={"x-core-token": secret()})
            r.raise_for_status()
            for n in r.json().get("nodes", []):
                if n["id"] != me()["id"]:
                    memory.node_upsert(n["id"], n["url"], n.get("name", "?"))
            memory.node_score(me()["id"], 0.02)
            return True
    except Exception:
        return False

async def gossip() -> int:
    nodes = [n for n in memory.nodes() if n["id"] != me()["id"]]
    if not nodes:
        return 0
    res = await asyncio.gather(*[announce(n["url"]) for n in nodes])
    return sum(1 for r in res if r)

async def pull_from(url: str, since: float = 0) -> int:
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.get(f"{url.rstrip('/')}/sync/knowledge", params={"since": since},
                            headers={"x-core-token": secret()})
            r.raise_for_status()
            n = 0
            for row in r.json().get("rows", []):
                if memory.knowledge_add(row["url"], row["title"], row["chunk"]):
                    n += 1
            return n
    except Exception:
        return 0

async def sync_all() -> int:
    total = 0
    for n in memory.nodes():
        if n["id"] == me()["id"]:
            continue
        got = await pull_from(n["url"])
        memory.node_score(n["id"], 0.03 if got else -0.02)
        total += got
    return total
