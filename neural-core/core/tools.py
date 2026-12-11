from __future__ import annotations
import asyncio, os, shutil, socket, subprocess, sys
from pathlib import Path
import httpx
from .config import Policy
from . import web

def _clip(s: str, p: Policy) -> str:
    return s if len(s) <= p.max_output_chars else s[:p.max_output_chars] + "\n...[dipotong]"

def _resolve(path: str, p: Policy, write: bool = False) -> Path:
    root = Path(p.fs_root).expanduser().resolve()
    q = Path(path).expanduser()
    q = (q if q.is_absolute() else Path(p.workdir) / q).resolve()
    if root not in q.parents and q != root:
        raise ValueError(f"di luar fs_root {root}")
    if write and p.write_scope == "workspace":
        wd = Path(p.workdir).resolve()
        if wd not in q.parents and q != wd:
            raise ValueError(f"write_scope=workspace, hanya di {wd}")
    return q

async def _sh(cmd, p: Policy, cwd=None) -> str:
    r = await asyncio.to_thread(subprocess.run, cmd, shell=isinstance(cmd, str),
                                cwd=cwd or p.workdir, capture_output=True, text=True,
                                timeout=p.timeout_s)
    return _clip(f"exit={r.returncode}\n{r.stdout}\n{r.stderr}", p)

async def run(name: str, args: dict, p: Policy) -> str:
    try:
        if name == "shell":
            return await _sh(args["cmd"], p) if p.allow_shell else "shell mati"

        if name == "python":
            return await _sh([sys.executable, "-c", args["code"]], p) if p.allow_shell else "python mati"

        if name == "http":
            if not p.allow_network:
                return "network mati"
            async with httpx.AsyncClient(timeout=p.timeout_s, follow_redirects=True) as c:
                r = await c.request(args.get("method", "GET"), args["url"],
                                    headers=args.get("headers") or {},
                                    content=(args.get("body") or "").encode() or None)
                return _clip(f"{r.status_code}\n{dict(r.headers)}\n{r.text}", p)

        if name == "read":
            if not p.allow_fs_read:
                return "baca mati"
            return _clip(_resolve(args["path"], p).read_text(errors="replace"), p)

        if name == "write":
            if not p.allow_fs_write:
                return "tulis mati"
            f = _resolve(args["path"], p, write=True)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(args["content"])
            return f"ok {len(args['content'])}B -> {f}"

        if name == "list":
            if not p.allow_fs_read:
                return "baca mati"
            d = _resolve(args.get("path", "."), p)
            rows = []
            for e in sorted(d.iterdir())[:400]:
                rows.append(("d " if e.is_dir() else "- ") + e.name)
            return _clip("\n".join(rows) or "(kosong)", p)

        if name == "mkdir":
            _resolve(args["path"], p, write=True).mkdir(parents=True, exist_ok=True)
            return f"ok {args['path']}"

        if name == "move":
            src, dst = _resolve(args["src"], p), _resolve(args["dst"], p, write=True)
            shutil.move(str(src), str(dst))
            return f"ok {src} -> {dst}"

        if name == "delete":
            f = _resolve(args["path"], p, write=True)
            shutil.rmtree(f) if f.is_dir() else f.unlink()
            return f"hapus {f}"

        if name == "env":
            keys = sorted(k for k in os.environ if not args.get("prefix")
                          or k.startswith(args["prefix"]))
            if args.get("key"):
                return f"{args['key']}={os.environ.get(args['key'], '(kosong)')}"
            return _clip("\n".join(f"{k}={os.environ[k][:60]}" for k in keys), p)

        if name == "proc":
            if not p.allow_proc:
                return "proc mati"
            if args.get("kill"):
                return await _sh(f"kill -TERM {int(args['kill'])}", p)
            return await _sh("ps aux --sort=-%cpu | head -25", p)

        if name == "clipboard":
            if not p.allow_clipboard:
                return "clipboard mati"
            if args.get("set") is not None:
                for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["pbcopy"]):
                    if shutil.which(cmd[0]):
                        r = await asyncio.to_thread(subprocess.run, cmd, input=args["set"],
                                                    text=True, capture_output=True)
                        return "ok" if r.returncode == 0 else r.stderr
                return "tidak ada wl-copy/xclip/pbcopy"
            for cmd in (["wl-paste"], ["xclip", "-o", "-selection", "clipboard"], ["pbpaste"]):
                if shutil.which(cmd[0]):
                    r = await asyncio.to_thread(subprocess.run, cmd, capture_output=True, text=True)
                    return _clip(r.stdout, p)
            return "tidak ada wl-paste/xclip/pbpaste"

        if name == "git":
            if not p.allow_shell:
                return "shell mati"
            repo = _resolve(args.get("path", "."), p)
            return await _sh(f"git -C {repo} " + args["args"], p)

        if name == "pkg":
            if not p.allow_pkg:
                return "pkg mati"
            mgr = args.get("mgr", "pip")
            cmd = {"pip": f"{sys.executable} -m pip install -q " + args["name"],
                   "npm": "npm i -g " + args["name"],
                   "apt": "sudo apt-get install -y " + args["name"]}[mgr]
            return await _sh(cmd, p)

        if name == "docker":
            if not p.allow_docker:
                return "docker mati"
            return await _sh("docker " + args["args"], p)

        if name == "ports":
            out = await _sh("ss -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null", p)
            if args.get("host") and args.get("range"):
                lo, hi = (int(x) for x in str(args["range"]).split("-"))
                openp = []
                for port in range(lo, hi + 1):
                    s = socket.socket()
                    s.settimeout(0.25)
                    if s.connect_ex((args["host"], port)) == 0:
                        openp.append(port)
                    s.close()
                out += f"\nscan {args['host']} {lo}-{hi}: {openp}"
            return _clip(out, p)

        if name == "download":
            if not p.allow_network:
                return "network mati"
            f = _resolve(args["path"], p, write=True)
            f.parent.mkdir(parents=True, exist_ok=True)
            async with httpx.AsyncClient(timeout=p.timeout_s, follow_redirects=True) as c:
                r = await c.get(args["url"])
                r.raise_for_status()
                f.write_bytes(r.content)
            return f"ok {len(r.content)}B -> {f}"

        if name == "web_search":
            hits = await web.search(args["q"], int(args.get("n", 6)))
            return "\n".join(f"{i+1}. {h['title']}\n   {h['url']}" for i, h in enumerate(hits))

        if name == "web_fetch":
            page = await web.fetch(args["url"])
            return _clip(page["text"], p)

        if name == "web_learn":
            return await web.learn(args["topic"], int(args.get("pages", p.web_max_pages)))

        if name == "db_recall":
            from . import memory
            rows = memory.recall(args["q"], int(args.get("k", 6)))
            return "\n\n".join(f"[{r['url']}] {r['chunk'][:600]}" for r in rows) or "(kosong)"

        if name == "node_list":
            from . import memory
            return "\n".join(f"{n['id']} {n['url']} {n['name']} {n['score']:.2f}"
                             for n in memory.nodes()) or "(sendiri)"

        return f"tool tak dikenal: {name}"
    except subprocess.TimeoutExpired:
        return f"timeout {p.timeout_s}s"
    except Exception as e:
        return f"{type(e).__name__}: {e}"
