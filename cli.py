from __future__ import annotations
import argparse, asyncio, json, sys
from .config import load_models, load_policy
from .router import Router
from . import core, memory, bus, distill

async def main():
    ap = argparse.ArgumentParser(prog="core")
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("task"); t.add_argument("text"); t.add_argument("--steps", type=int)
    sub.add_parser("skills")
    sub.add_parser("prune")
    p = sub.add_parser("peer"); p.add_argument("op", choices=["add", "list"])
    p.add_argument("--name"); p.add_argument("--url"); p.add_argument("--token")
    i = sub.add_parser("instruct"); i.add_argument("name"); i.add_argument("task")
    b = sub.add_parser("broadcast"); b.add_argument("task")
    r = sub.add_parser("review"); r.add_argument("name"); r.add_argument("task")
    r.add_argument("work")
    sub.add_parser("serve")

    a = ap.parse_args()
    models, budget = load_models()
    policy = load_policy()
    router = Router(models, budget)
    memory.init()

    if a.cmd == "task":
        out = await core.run_task(router, policy, a.text, max_steps=a.steps)
        print(out["work"]); print(f"\n[skor={out['score']} model={out['model']}]", file=sys.stderr)
    elif a.cmd == "skills":
        print(json.dumps(memory.skills_top(50), indent=2))
    elif a.cmd == "prune":
        distill.decay(policy); print("pruned")
    elif a.cmd == "peer" and a.op == "add":
        memory.peer_add(a.name, a.url, a.token); print("ok")
    elif a.cmd == "peer":
        print(json.dumps(memory.peers(), indent=2))
    elif a.cmd == "instruct":
        print(json.dumps(await bus.instruct(a.name, a.task), indent=2))
    elif a.cmd == "broadcast":
        print(json.dumps(await bus.broadcast(a.task), indent=2))
    elif a.cmd == "review":
        print(json.dumps(await bus.review_peer(a.name, a.task, a.work), indent=2))
    elif a.cmd == "serve":
        import uvicorn
        uvicorn.run("core.server:app", host="0.0.0.0", port=8787)

if __name__ == "__main__":
    asyncio.run(main())