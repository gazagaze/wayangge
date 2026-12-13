from __future__ import annotations

import argparse
import asyncio
import dataclasses
import os

from darkcode.config import Config


class StdoutUI:
    async def emit(self, kind: str, text: str) -> None:
        print(text, end="" if kind == "delta" else "\n", flush=True)

    def warn(self, text: str) -> None:
        print(f"[warn] {text}", flush=True)

    def info(self, text: str) -> None:
        print(text, flush=True)

    def error(self, text: str) -> None:
        print(f"[error] {text}", flush=True)


def _env_key(provider: str) -> str:
    names = ["DARKCODE_API_KEY"]
    names.append("ANTHROPIC_API_KEY" if provider == "anthropic" else "OPENAI_API_KEY")
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return ""


def _config(provider: str | None = None, permissions: str | None = None) -> Config:
    cfg = Config()
    provider = provider or os.environ.get("DARKCODE_PROVIDER") or cfg.model.provider
    model = dataclasses.replace(cfg.model, provider=provider)
    if not model.api_key:
        model = dataclasses.replace(model, api_key=_env_key(provider))
    base_url = os.environ.get("DARKCODE_BASE_URL")
    if base_url and not model.base_url:
        model = dataclasses.replace(model, base_url=base_url)
    name = os.environ.get("DARKCODE_MODEL")
    if name:
        model = dataclasses.replace(model, name=name)
    permissions = permissions or os.environ.get("DARKCODE_PERMISSIONS") or cfg.permissions
    return dataclasses.replace(cfg, model=model, permissions=permissions)


async def _run(task: str, perm: str, provider: str | None) -> int:
    from darkcode.agent.agent import Agent

    agent = Agent(_config(provider, perm), StdoutUI())
    try:
        print(await agent.run(task))
        return 0
    finally:
        await agent.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="darkcode")
    sub = parser.add_subparsers(dest="cmd", required=True)

    serve = sub.add_parser("serve", help="jalankan server HTTP")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--token", default=os.environ.get("DARKCODE_TOKEN", ""))
    serve.add_argument("--concurrency", type=int, default=2)
    serve.add_argument("--provider")
    serve.add_argument("--permissions")

    run = sub.add_parser("run", help="jalankan satu task di terminal")
    run.add_argument("task")
    run.add_argument("--perm", default="readonly")
    run.add_argument("--provider")

    args = parser.parse_args(argv)
    if args.cmd == "serve":
        import uvicorn

        from darkcode.server.app import create_app

        app = create_app(_config(args.provider, args.permissions),
                         token=args.token, concurrency=args.concurrency)
        uvicorn.run(app, host=args.host, port=args.port)
        return 0
    return asyncio.run(_run(args.task, args.perm, args.provider))


if __name__ == "__main__":
    raise SystemExit(main())
