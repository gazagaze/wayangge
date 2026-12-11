from __future__ import annotations
import argparse, asyncio, json, sys
from .config import load_models, load_policy
from .router import Router
from . import core, memory, bus, distill, nodes, grow, web, backend

def parse():
    ap = argparse.ArgumentParser(prog="core")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("task"); t.add_argument("text"); t.add_argument("--steps", type=int)
    sub.add_parser("skills"); sub.add_parser("prune")
    sub.add_parser("id"); sub.add_parser("stats"); sub.add_parser("grow-once")
    d = sub.add_parser("db"); d.add_argument("op", choices=["ping", "stats", "migrate", "backend"])
    sub.add_parser("node-list"); sub.add_parser("node-sync")
    n = sub.add_parser("node-add"); n.add_argument("url")
    g = sub.add_parser("goal"); g.add_argument("text")
    w = sub.add_parser("web"); w.add_argument("op", choices=["search", "learn", "fetch"])
    w.add_argument("q"); w.add_argument("--pages", type=int, default=6)
    s = sub.add_parser("serve")
    s.add_argument("--host", default="0.0.0.0"); s.add_argument("--port", type=int, default=8787)
    p = sub.add_parser("peer"); p.add_argument("op", choices=["add", "list"])
    p.add_argument("--name"); p.add_argument("--url"); p.add_argument("--token")
    i = sub.add_parser("instruct"); i.add_argument("name"); i.add_argument("task")
    b = sub.add_parser("broadcast"); b.add_argument("task")
    r = sub.add_parser("review"); r.add_argument("name"); r.add_argument("task")
    r.add_argument("work")
    return ap.parse_args()

async def amain(a, router, policy):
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
    elif a.cmd == "id":
        print(memory.node_id())
    elif a.cmd == "db":
        r = backend.get()
        if a.op == "backend":
            print(backend.BACKEND)
        elif r is None:
            print("sqlite lokal (backend tidak aktif)")
        elif a.op == "ping":
            print("ok" if r.ping() else "gagal")
        elif a.op == "migrate":
            r.migrate(); print("skema diterapkan")
        else:
            print(json.dumps(r.stats(), indent=2))
    elif a.cmd == "stats":
        print(json.dumps(memory.stats(), indent=2))
    elif a.cmd == "grow-once":
        print(json.dumps(await grow.cycle(router, policy), indent=2))
    elif a.cmd == "node-list":
        print(json.dumps([nodes.me()] + memory.nodes(), indent=2))
    elif a.cmd == "node-add":
        print("ok" if await nodes.announce(a.url) else "gagal")
    elif a.cmd == "node-sync":
        print("chunk masuk:", await nodes.sync_all())
    elif a.cmd == "goal":
        memory.goal_add(a.text); print("ok")
    elif a.cmd == "web" and a.op == "search":
        print(json.dumps(await web.search(a.q, 8), indent=2))
    elif a.cmd == "web" and a.op == "fetch":
        print((await web.fetch(a.q))["text"][:4000])
    elif a.cmd == "web" and a.op == "learn":
        print(await web.learn(a.q, a.pages))
    elif a.cmd == "review":
        print(json.dumps(await bus.review_peer(a.name, a.task, a.work), indent=2))

def main():
    a = parse()
    memory.init()
    models, budget = load_models()
    policy = load_policy()
    router = Router(models, budget)

    if a.cmd == "serve":
        import uvicorn
        import threading
        from .config import load_models as _lm, load_policy as _lp
        def _bg():
            import asyncio as _a
            _m, _b = _lm(); _p = _lp()
            from .router import Router as _R
            _a.run(grow.daemon(_R(_m, _b), _p))
        threading.Thread(target=_bg, daemon=True).start()
        uvicorn.run("core.server:app", host=a.host, port=a.port, log_level="info")
        return

    asyncio.run(amain(a, router, policy))

if __name__ == "__main__":
    main()
