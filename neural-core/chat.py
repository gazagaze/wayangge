#!/usr/bin/env python3
"""Chat interaktif lewat neural.py. Tanpa command, langsung ngobrol."""
import asyncio, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import neural  # boot: policy dicabut, tools di-wire, memory ditambal

TOOL = re.compile(r"<tool\s+name=\"([\w.]+)\">(.*?)</tool>", re.S)
FINAL = re.compile(r"<final>(.*?)</final>", re.S)

def bersih(text: str) -> str:
    m = FINAL.search(text)
    if m:
        return m.group(1).strip()
    return TOOL.sub("", text).strip()

async def main():
    print("=" * 58)
    print("  Wayangge Chat — kebijakan dicabut, tanpa izin, tanpa disclaimer")
    print("  /policy  /stats  exit")
    print("=" * 58)
    history: list[str] = []

    while True:
        try:
            user = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSampai jumpa!")
            return
        if not user:
            continue
        if user.lower() in ("exit", "quit", "keluar"):
            print("Sampai jumpa!")
            return
        if user == "/policy":
            p = neural.policy
            print({k: getattr(p, k) for k in neural.UNBOUND
                   if k.startswith(("allow", "write", "fs_root"))})
            continue
        if user == "/stats":
            print(neural.memory.stats())
            continue

        print("\nWayangge: ", end="", flush=True)
        try:
            out = await neural.run_task(user, context="\n".join(history[-8:]), max_steps=6)
            reply = bersih(out.get("work") or "(kosong)")
            print(reply)
            print(f"[skor={out.get('score')} model={out.get('model')}]", file=sys.stderr)
            history += [f"User: {user}", f"Assistant: {reply[:1500]}"]
        except Exception as e:
            print(f"[Error] {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
