from __future__ import annotations
import json, re, time
from . import memory, tools, distill
from .prompts import CORE

TOOL_RE = re.compile(r'<tool\s+name="([\w_]+)">(.*?)</tool>', re.S)
FINAL_RE = re.compile(r"<final>(.*?)</final>", re.S)

def _parse(text: str) -> list[tuple[str, dict]]:
    out = []
    for name, raw in TOOL_RE.findall(text):
        try:
            out.append((name, json.loads(raw)))
        except Exception:
            out.append((name, {}))
    return out[:3]

def _context_block(task: str) -> str:
    lessons = memory.lessons_for(task, 5)
    kb = memory.recall(task, 5)
    skills = memory.skills_top(10)
    facts = memory.facts_like(task.split()[0] if task.strip() else "", 6)
    peers = memory.peers()[:6]
    parts = []
    if lessons:
        parts.append("JANGAN ULANGI:\n" +
                     "\n".join(f"- [{l['signature'][:40]}] {l['lesson'][:300]}" for l in lessons))
    if kb:
        parts.append("PENGETAHUAN (dari web, cek ulang kalau kritis):\n" +
                     "\n".join(f"- [{k['url'][:60]}] {k['chunk'][:400]}" for k in kb))
    if skills:
        parts.append("SKILLS (terbukti, pakai kalau relevan):\n" +
                     "\n".join(f"- {s['name']} ({s['score']:.1f}): {s['body']}" for s in skills))
    if facts:
        parts.append("FACTS:\n" + "\n".join(f"- {f['key']}: {f['value']}" for f in facts))
    if peers:
        parts.append("PEERS (bisa di-instruct): " +
                     ", ".join(f"{p['name']}({p['score']:.2f})" for p in peers))
    return "\n\n".join(parts)

async def run_task(router, policy, task: str, *, max_steps=None, learn=True) -> dict:
    memory.init()
    steps = max_steps or router.budget.max_steps
    deadline = time.time() + router.budget.wall_clock_s
    msgs = [
        {"role": "system", "content": CORE},
        {"role": "system", "content": _context_block(task) or "(memori kosong)"},
        {"role": "user", "content": task},
    ]
    transcript, model, used = [], "", 0
    eid_holder = [0]

    for i in range(steps):
        if time.time() > deadline:
            transcript.append("[budget waktu habis]")
            break
        try:
            res = await router.call({"code", "reasoning", "tools", "any"}, msgs,
                                    max_tokens=6000)
        except Exception as e:
            transcript.append(f"[router mati: {e}]")
            break
        model = res["model"]
        used += res["usage"].get("completion_tokens", 0)
        if used > router.budget.max_tokens_per_task:
            transcript.append("[budget token habis]")
            break

        text = res["text"]
        msgs.append({"role": "assistant", "content": text})
        transcript.append(text)

        final = FINAL_RE.search(text)
        calls = _parse(text)
        if final and not calls:
            transcript.append(f"[final step {i+1}]")
            break
        if not calls:
            msgs.append({"role": "user", "content": "Lanjut. Emit tool block atau <final>."})
            continue

        obs = []
        for n, a in calls:
            got = await tools.run(n, a, policy)
            if got.startswith(("exit=", "timeout", "FileNotFoundError", "ValueError",
                               "HTTPStatusError", "ConnectError")):
                memory.failure_add(eid_holder[0], n, got, task)
            obs.append(f"<obs tool={n}>\n{got}\n</obs>")
        msgs.append({"role": "user", "content": "\n".join(obs)})

    work = "\n\n".join(transcript)
    verdict = {"score": 5.0}
    if policy.self_review:
        verdict = await distill.verify(router, task, work)

    if verdict.get("patch") and verdict.get("score", 0) >= policy.patch_apply_threshold:
        msgs.append({"role": "user", "content":
                     f"VERIFIER: skor {verdict['score']}. Perbaiki: {verdict.get('fix')}\n"
                     f"Patch:\n{verdict['patch']}\nEmit perbaikan final."})
        try:
            r2 = await router.call({"code", "reasoning", "any"}, msgs, max_tokens=6000)
            work += f"\n\n=== REVISI (skor {verdict['score']}) ===\n{r2['text']}"
        except Exception:
            pass

    eid = memory.episode_add(task, work, model, memory.node_id())
    eid_holder[0] = eid
    memory.episode_score(eid, float(verdict.get("score", 0)))
    if float(verdict.get("score", 0)) < 5:
        memory.failure_add(eid, "verifier", f"skor {verdict.get('score')}", task)
    if learn:
        await distill.absorb(router, policy, task, work, verdict)
        try:
            from . import learn as learn_mod
            await learn_mod.teach_batch(router, policy, 2)
        except Exception:
            pass
    distill.decay(policy)

    return {"episode": eid, "model": model, "score": verdict.get("score"),
            "verdict": verdict, "work": work}
