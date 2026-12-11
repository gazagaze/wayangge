from __future__ import annotations
import asyncio, json, re
from . import memory, learn, nodes, distill, web, core

CONSOLIDATE = """Ringkas chunk berikut menjadi fakta padat. JSON only:
{"facts":[{"key":"topik:subjek","value":"klaim","confidence":0.0}]}

SUMBER: {src}
TEKS: {text}"""

async def consolidate(router, policy, limit: int = 12) -> int:
    rows = memory.knowledge_unsummarized(limit)
    if not rows:
        return 0
    for r in rows:
        try:
            res = await router.call({"fast", "cheap", "any"}, [
                {"role": "system", "content": "Konsolidator. JSON only."},
                {"role": "user", "content": CONSOLIDATE.format(src=r["url"], text=r["chunk"][:3000])},
            ], max_tokens=700, temperature=0.1)
            m = re.search(r"\{.*\}", res["text"], re.S)
            data = json.loads(m.group(0)) if m else {}
            for f in data.get("facts", [])[:5]:
                if f.get("key") and f.get("value"):
                    memory.fact_upsert(f["key"], f["value"],
                                       float(f.get("confidence", 0.4)), r["url"])
        except Exception:
            pass
    memory.knowledge_mark([r["id"] for r in rows])
    memory.growth_log("consolidate", f"{len(rows)} chunk")
    return len(rows)

async def fill_gaps(router, policy) -> int:
    weak = memory.facts_weak(3)
    for f in weak:
        try:
            await web.learn(f["key"].replace(":", " "), 3)
        except Exception:
            pass
    return len(weak)

async def autotask(router, policy) -> str | None:
    goal = memory.goal_next()
    if not goal:
        return None
    r = await core.run_task(router, policy, goal, max_steps=12)
    memory.growth_log("autotask", f"{goal[:80]} skor={r['score']}")
    return goal

async def cycle(router, policy) -> dict:
    out = {}
    out["lessons"] = await learn.teach_batch(router, policy)
    out["consolidated"] = await consolidate(router, policy)
    out["gaps"] = await fill_gaps(router, policy)
    out["sync"] = await nodes.sync_all()
    out["gossip"] = await nodes.gossip()
    distill.decay(policy)
    if policy.autotask:
        out["autotask"] = await autotask(router, policy)
    memory.growth_log("cycle", json.dumps({k: v for k, v in out.items() if v}))
    return out

async def daemon(router, policy):
    while True:
        try:
            r = await cycle(router, policy)
            print("[grow]", r, flush=True)
        except Exception as e:
            print("[grow] gagal:", e, flush=True)
        await asyncio.sleep(policy.grow_interval_s)
