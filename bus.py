from __future__ import annotations
import hmac, hashlib, json
import httpx
from . import memory

def sign(token: str, body: bytes) -> str:
    return hmac.new(token.encode(), body, hashlib.sha256).hexdigest()

async def send(peer: dict, intent: str, payload: dict, timeout: int = 240) -> dict:
    """instruct / review / learn ke peer."""
    body = json.dumps({"intent": intent, "payload": payload}).encode()
    headers = {"content-type": "application/json",
               "x-core-token": peer["token"],
               "x-core-sig": sign(peer["token"], body)}
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.post(f"{peer['url'].rstrip('/')}/inbound", content=body, headers=headers)
            r.raise_for_status()
            return r.json()
    except Exception as e:
        memory.peer_score(peer["name"], -0.05)
        return {"ok": False, "error": str(e)}

async def instruct(name: str, task: str, context: str = "") -> dict:
    for p in memory.peers():
        if p["name"] == name:
            return await send(p, "instruct", {"task": task, "context": context})
    return {"ok": False, "error": "peer tak ada"}

async def broadcast(task: str, context: str = "") -> list[dict]:
    import asyncio
    return await asyncio.gather(*[send(p, "instruct", {"task": task, "context": context})
                                  for p in memory.peers()])

async def review_peer(name: str, task: str, work: str) -> dict:
    """Koreksi agent lain, lalu catat track record-nya."""
    for p in memory.peers():
        if p["name"] == name:
            out = await send(p, "review", {"task": task, "work": work})
            verdict = out.get("verdict", {})
            memory.peer_score(name, 0.04 if verdict.get("score", 0) >= 7 else -0.06)
            return out
    return {"ok": False, "error": "peer tak ada"}

def verify_sig(token: str, body: bytes, sig: str) -> bool:
    return hmac.compare_digest(sign(token, body), sig)