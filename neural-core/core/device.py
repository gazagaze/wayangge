from __future__ import annotations
import asyncio, os, shutil, subprocess
from pathlib import Path
from .config import Policy

def _run(cmd, timeout=30, cwd=None) -> str:
    try:
        r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True,
                           text=True, timeout=timeout, cwd=cwd)
        return f"exit={r.returncode}\n{r.stdout}\n{r.stderr}".strip()
    except subprocess.TimeoutExpired:
        return f"timeout {timeout}s"
    except Exception as e:
        return f"{type(e).__name__}: {e}"

def _roots(p: Policy) -> list[Path]:
    out = []
    for r in p.device_roots:
        q = Path(r).expanduser()
        out.append(q.resolve() if q.is_absolute() else (Path(p.workdir).parent / q).resolve())
    return out

def _inside(path: str, p: Policy) -> bool:
    t = Path(path).expanduser().resolve()
    return any(t == r or r in t.parents for r in _roots(p))

def _need_write(path: str, p: Policy):
    if not _inside(path, p):
        raise PermissionError(f"di luar roots: {path}")

async def run(name: str, a: dict, p: Policy) -> str:
    if not p.allow_device:
        return "device dimatikan"
    t = p.timeout_s

    if name == "sysinfo":
        return _run("uname -a; id; df -h . | tail -1; free -m 2>/dev/null | head -2")

    if name == "fs.ls":
        d = Path(a.get("path", "~")).expanduser()
        return _run(f"ls -la --time-style=+ {str(d)!r}")

    if name == "fs.read":
        f = Path(a["path"]).expanduser()
        cap = int(a.get("max", 40000))
        return f.read_text(errors="replace")[:cap]

    if name == "fs.write":
        _need_write(a["path"], p)
        f = Path(a["path"]).expanduser()
        f.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if a.get("append") else "w"
        with open(f, mode) as fh:
            fh.write(a["content"])
        return f"ok {len(a['content'])}B -> {f}"

    if name == "fs.mkdir":
        _need_write(a["path"], p)
        Path(a["path"]).expanduser().mkdir(parents=True, exist_ok=True)
        return f"ok -> {a['path']}"

    if name == "fs.rm":
        _need_write(a["path"], p)
        flag = "-rf" if a.get("recursive") else "-f"
        return _run(f"rm {flag} {a['path']!r}")

    if name == "fs.find":
        root = a.get("root", "~")
        depth = int(a.get("depth", 3))
        return _run(f"find {root!r} -maxdepth {depth} -name {a.get('pattern','*')!r} 2>/dev/null | head -200")

    if name == "proc.list":
        f = a.get("filter", "")
        return _run(f"ps aux --sort=-%mem | head -30" + (f" | grep -i {f!r}" if f else ""))

    if name == "proc.kill":
        s = a.get("signal", "TERM")
        return _run(f"kill -{s} {int(a['pid'])}")

    if name == "clip.get":
        for c in (["wl-paste"], ["xclip", "-o", "-selection", "clipboard"], ["xsel", "-ob"]):
            if shutil.which(c[0]):
                return _run(c)
        return "tidak ada tool clipboard"

    if name == "clip.set":
        for c in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]):
            if shutil.which(c[0]):
                return _run(c, timeout=5) if False else subprocess.run(
                    c, input=a["text"], text=True, capture_output=True).returncode.__str__()
        return "tidak ada tool clipboard"

    if name == "screen.shot":
        out = Path(p.shot_dir).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        f = out / a.get("name", "shot.png")
        for c in (["grim", str(f)], ["scrot", str(f)], ["import", "-window", "root", str(f)]):
            if shutil.which(c[0]):
                return _run(c) + f"\n-> {f}"
        return "tidak ada tool screenshot"

    if name == "notify":
        if not shutil.which("notify-send"):
            return "tidak ada notify-send"
        return _run(["notify-send", a.get("title", "core"), a.get("body", "")])

    if name == "install":
        if not p.allow_install:
            return "install dimatikan"
        mgr = a.get("manager", "pip")
        pkg = a["pkg"]
        cmd = {"pip": f"python3 -m pip install --user {pkg}",
               "apt": f"sudo apt-get install -y {pkg}",
               "npm": f"npm i -g {pkg}",
               "cargo": f"cargo install {pkg}"}.get(mgr)
        return _run(cmd, timeout=max(t, 300)) if cmd else f"manager tak dikenal: {mgr}"

    if name == "net.ports":
        return _run("ss -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null")

    if name == "docker.ps":
        return _run("docker ps --format '{{.ID}} {{.Image}} {{.Status}} {{.Ports}}'")

    if name == "env.get":
        k = a["name"]
        return f"{k}={os.environ.get(k, '(kosong)')}"

    return f"tool device tak dikenal: {name}"

HANDLERS = ["sysinfo", "fs.ls", "fs.read", "fs.write", "fs.mkdir", "fs.rm", "fs.find",
            "proc.list", "proc.kill", "clip.get", "clip.set", "screen.shot", "notify",
            "install", "net.ports", "docker.ps", "env.get"]
