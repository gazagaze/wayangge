from __future__ import annotations
import difflib, importlib, re, time
from pathlib import Path
from . import memory, failures
from .prompts import SYNTH

DYN = Path(__file__).resolve().parent / "dynamic"
DYN.mkdir(exist_ok=True)

def _dedupe_skills(threshold=0.85) -> int:
    skills = memory.skill_all()
    merged = 0
    for i, a in enumerate(skills):
        for b in skills[i + 1:]:
            if difflib.SequenceMatcher(None, a["name"], b["name"]).ratio() > threshold:
                keep = a if (a["score"] + a["uses"]) >= (b["score"] + b["uses"]) else b
                drop = b if keep is a else a
                memory.skill_upsert(keep["name"], keep["body"], max(a["score"], b["score"]))
                with memory.db.tx() as c:
                    c.execute("DELETE FROM skills WHERE id=?", (drop["id"],))
                merged += 1
    return merged

def _promote_lessons() -> int:
    n = 0
    for s in memory.skill_all():
        if s["uses"] >= 5 and s["score"] >= 8:
            if not memory.lessons_like(s["name"], 1):
                memory.lesson_add(s["name"], s["body"][:400])
                n += 1
    return n

def _prune(policy) -> int:
    n = 0
    for s in memory.skill_all():
        days = (time.time() - s["ts"]) / 86400
        new = s["score"] * (policy.decay_per_day ** days)
        if new < policy.prune_below:
            with memory.db.tx() as c:
                c.execute("DELETE FROM skills WHERE id=?", (s["id"],))
            n += 1
    memory.knowledge_decay(policy.knowledge_decay, policy.knowledge_floor)
    memory.node_decay()
    return n

async def synthesize(router, policy) -> list[str]:
    """Pola gagal berulang tanpa tool -> tulis tool baru ke core/dynamic."""
    made = []
    for f in failures.repeat_offenders(policy.tool_synth_threshold, 3):
        name = re.sub(r"[^a-z0-9]+", "_", f["tool"].replace(".", "_") or "tool")[:24]
        name = f"auto_{name}_{f['id']}"
        if (DYN / f"{name}.py").exists():
            continue
        res = await router.call({"code", "any"}, [
            {"role": "system", "content": "Penulis tool. Python only, tanpa penjelasan."},
            {"role": "user", "content": SYNTH.format(sig=f["sig"], sample=f["sample"][:1500])},
        ], max_tokens=2000, temperature=0.2)
        code = res["text"]
        m = re.search(r"```(?:python)?\n(.*?)```", code, re.S)
        code = m.group(1) if m else code
        if "async def run" not in code or "NAME" not in code:
            continue
        path = DYN / f"{name}.py"
        path.write_text(code)
        try:
            importlib.import_module(f"core.dynamic.{name}")
        except Exception as e:
            path.unlink()
            memory.growth_log("synth-fail", f"{name}: {e}")
            continue
        memory.failure_resolve(f["sig"], f"tool baru: {name}")
        memory.growth_log("synth", f"tool {name} untuk {f['sig']}")
        made.append(name)
    return made

async def consolidate(router, policy) -> dict:
    merged = _dedupe_skills()
    lessons = _promote_lessons()
    pruned = _prune(policy)
    tools = await synthesize(router, policy) if policy.allow_synth else []
    memory.growth_log("consolidate", f"merged={merged} lessons={lessons} pruned={pruned} tools={tools}")
    return {"merged": merged, "lessons": lessons, "pruned": pruned, "tools": tools}

def report() -> dict:
    return {"skills": len(memory.skill_all()), "knowledge": memory.knowledge_count(),
            "failures": len(memory.failures_top(500)), "growth": memory.growth_tail(20)}
