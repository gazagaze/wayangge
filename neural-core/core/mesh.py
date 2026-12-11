from __future__ import annotations
import asyncio, json, os, socket
import httpx
from . import memory, bus

def self_name() -> str:
    return os.environ.get("CORE_NAME") or socket.gethostname()

def self_url() -> str:
    return os.environ.get("CORE_URL", f"http://{socket.gethostname()}:8787")

async def hello(seed_url: str, seed_token: str, caps: list[str]) -> dict:
    body = json.dumps({"name": self_name(), "url": self_url(), "caps": caps}).encode()
    headers = {"content-type": "application/json", "x-core-token": seed_token,
               "x-core-sig": bus.sign(seed_token, body)}
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{seed_url.rstrip('/')}/mesh/hello", content=body, headers=headers)
            r.raise_for_status()
            data = r.json()
        memory.node_upsert(seed_url, seed_url, seed_token, ",".join(caps))
        for p in data.get("peers", []):
            memory.node_upsert(p["name"], p["url"], p.get("token", seed_token),
                               p.get("caps", ""))
        memory.growth_log("mesh-join", seed_url)
        return {"ok": True, "peers": len(data.get("peers", []))}
    except Exception as e:
        return {"ok": False, "error": str(e)}

async def gossip(caps: list[str]) -> int:
    added = 0
    for n in memory.nodes():
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(f"{n['url'].rstrip('/')}/mesh/peers",
                                headers={"x-core-token": n["token"]})
                r.raise_for_status()
                for p in r.json().get("peers", []):
                    if p["name"] not in [x["name"] for x in memory.nodes()]:
                        memory.node_upsert(p["name"], p["url"], p.get("token", n["token"]),
                                           p.get("caps", ""))
                        added += 1
            memory.node_score(n["name"], 0.02)
        except Exception:
            memory.node_score(n["name"], -0.05)
    if added:
        memory.growth_log("gossip", f"+{added} peer")
    return added

def by_cap(cap: str) -> list[dict]:
    return [n for n in memory.nodes() if cap in (n.get("caps") or "")]

async def delegate(cap: str, task: str, context: str = "") -> dict:
    for n in by_cap(cap):
        out = await bus.send(n, "instruct", {"task": task, "context": context})
        if out.get("ok"):
            memory.node_score(n["name"], 0.03)
            return {"ok": True, "node": n["name"], **out}
        memory.node_score(n["name"], -0.05)
    return {"ok": False, "error": f"tidak ada node dengan cap {cap}"}
