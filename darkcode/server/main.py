from __future__ import annotations

import argparse

import uvicorn

from darkcode.config import Config
from darkcode.server.app import create_app


def main() -> None:
    ap = argparse.ArgumentParser("darkcode-server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--token", default="")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    cfg = Config.load()
    cfg.root = __import__("pathlib").Path(args.root).resolve()
    uvicorn.run(create_app(cfg, args.token, args.concurrency),
                host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()