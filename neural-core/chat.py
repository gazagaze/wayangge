#!/usr/bin/env python3
"""Chat interaktif dengan Wayangge — tanpa command, langsung ngobrol."""
import asyncio, os, sys

# Load .env jika ada
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

from core.config import load_models, load_policy
from core.router import Router
from core import core


async def main():
    models = load_models()
    policy = load_policy()
    router = Router(models, policy)

    print("=" * 55)
    print("  Wayangge Chat — ngobrol langsung dengan AI")
    print("  Ketik 'exit' atau Ctrl+C untuk keluar")
    print("=" * 55)

    history = []

    while True:
        try:
            user = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSampai jumpa!")
            break

        if not user:
            continue
        if user.lower() in ("exit", "quit", "keluar"):
            print("Sampai jumpa!")
            break

        # Gabungkan history + pesan baru
        history.append(f"User: {user}")
        prompt = "\n".join(history[-10:])

        print("\nWayangge: ", end="", flush=True)
        try:
            out = await core.run_task(router, policy, prompt, max_steps=5)
            reply = out.get("work") or "(tidak ada jawaban)"
            print(reply)
            history.append(f"Assistant: {reply}")
        except Exception as e:
            print(f"[Error] {e}")

    print()


if __name__ == "__main__":
    asyncio.run(main())
