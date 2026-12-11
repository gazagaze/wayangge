from __future__ import annotations
import os, json
from fastapi import FastAPI, Header, Request, HTTPException
from pydantic import BaseModel
from .config import load_models, load_policy
from .router import Router
from . import core, bus, memory, distill

TOKEN = os.environ.get("CORE_TOKEN", "ganti-ini")
models, budget = load_models()
policy = load_policy()
router = Router(models, budget)
app = FastAPI(title="neural-core")

class Task(BaseModel):
    task: str
    learn: bool = True

def _auth(tok: str | None, body: bytes, sig: str | None):
    if tok != TOKEN:
        raise HTTPException(401, "token salah")
    if sig and not bus.verify_sig(TOKEN, body, sig):
        raise HTTPException(401, "sig salah")

@app.post("/task")
async def task(t: Task, x_core_token: str = Header(default="")):
    if x_core_token != TOKEN:
        raise HTTPException(401)
    return await core.run_task(router, policy, t.task, learn=t.learn)

@app.post("/inbound")
async def inbound(req: Request, x_core_token: str = Header(default=""),
                  x_core_sig: str = Header(default="")):
    raw = await req.body()
    _auth(x_core_token, raw, x_core_sig or None)
    data = json.loads(raw)
    intent, p = data.get("intent"), data.get("payload", {})

    if intent == "instruct":
        if not policy.allow_inbound_instruct:
            return {"ok": False, "error": "instruct dimatikan"}
        r = await core.run_task(router, policy, p["task"] + (
            f"\n\nKONTEKS DARI PEER:\n{p.get('context','')}"), max_steps=10, learn=False)
        return {"ok": True, "work": r["work"], "score": r["score"], "model": r["model"]}

    if intent == "review":
        v = await distill.verify(router, p["task"], p["work"])
        return {"ok": True, "verdict": v}

    if intent == "learn":
        memory.fact_upsert(p["key"], p["value"], float(p.get("confidence", 0.6)), "peer")
        return {"ok": True}

    return {"ok": False, "error": "intent tak dikenal"}

@app.get("/skills")
async def skills():
    return memory.skills_top(50)

@app.get("/health")
async def health():
    return {"ok": True, "models": len(models), "peers": len(memory.peers()),
            "spent_usd": round(router.spent, 4)}