from __future__ import annotations
import json, re, difflib, time
from . import memory
from .prompts import REVIEW, DISTILL

def _json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}

async def verify(router, task: str, work: str) -> dict:
    res = await router.call({"reasoning", "any"}, [
        {"role": "system", "content": "Verifier. JSON only."},
        {"role": "user", "content": REVIEW.format(task=task, work=work[:12000])},
    ], max_tokens=2048, temperature=0.1)
    d = _json(res["text"])
    d.setdefault("score", 5.0)
    return d

def _merge_skill(name: str, body: str, score: float, policy):
    """Ambil yang benar saja: gabung kalau duplikat, buang kalau lemah."""
    if score < policy.skill_min_score:
        return
    for s in memory.skills_top(200):
        ratio = difflib.SequenceMatcher(None, s["name"], name).ratio()
        if ratio > 0.82:
            best = s["body"] if len(s["body"]) > len(body) else body
            memory.skill_upsert(s["name"], best, max(score, s["score"]))
            return
    memory.skill_upsert(name, body, score)

async def absorb(router, policy, task: str, result: str, verdict: dict):
    if not policy.distill:
        return
    res = await router.call({"fast", "any"}, [
        {"role": "system", "content": "Distiller. JSON only."},
        {"role": "user", "content": DISTILL.format(
            task=task, result=result[:8000], verdict=json.dumps(verdict)[:2000])},
    ], max_tokens=1200, temperature=0.2)
    d = _json(res["text"])
    score = float(verdict.get("score", 5))
    for s in d.get("skills", [])[:6]:
        if s.get("name") and s.get("body"):
            _merge_skill(s["name"], s["body"], score, policy)
    for f in d.get("facts", [])[:12]:
        if f.get("key") and f.get("value"):
            memory.fact_upsert(f["key"], f["value"],
                               float(f.get("confidence", 0.5)) * score / 10, "self")

def decay(policy):
    """Yang tidak terpakai lapuk, di bawah ambang dibuang."""
    import sqlite3
    with memory._db() as c:
        rows = c.execute("SELECT id,name,score,ts FROM skills").fetchall()
        for r in rows:
            days = (time.time() - r["ts"]) / 86400
            new = r["score"] * (policy.decay_per_day ** days)
            if new < policy.prune_below:
                c.execute("DELETE FROM skills WHERE id=?", (r["id"],))
            else:
                c.execute("UPDATE skills SET score=? WHERE id=?", (new, r["id"]))