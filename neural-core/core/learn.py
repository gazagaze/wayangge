from __future__ import annotations
from . import memory
from .prompts import LESSON

async def teach_from_failure(router, policy, row: dict) -> str | None:
    res = await router.call({"reasoning", "cheap", "any"}, [
        {"role": "system", "content": "Analis kegagalan. Satu paragraf, tanpa basa-basi."},
        {"role": "user", "content": LESSON.format(tool=row["tool"], error=row["error"],
                                                  task=row["task"])},
    ], max_tokens=400, temperature=0.2)
    text = res["text"].strip()
    if len(text) < 20:
        return None
    sig = f"{row['tool']}:{row['error'][:80]}"
    memory.lesson_add(sig, text[:800], policy.lesson_min_score)
    memory.growth_log("lesson", sig[:120])
    return sig

async def teach_batch(router, policy, limit: int = 4) -> int:
    n = 0
    for row in memory.failures_untaught(limit):
        try:
            if await teach_from_failure(router, policy, row):
                n += 1
        except Exception:
            pass
    return n
