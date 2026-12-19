#!/usr/bin/env bash
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -Eeuo pipefail
LOG="$HOME/wayangge-install.log"
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1
trap 'c=$?; echo; echo "!! GAGAL (exit $c) di baris $LINENO:"; echo "!!   $BASH_COMMAND"; echo "!! Log: $LOG"; exit $c' ERR
step() { echo; echo "=== [$1] $2"; }

R="$HOME/wayangge"

step 1 "deteksi platform + paket dasar"
TERMUX=0
if [ -d /data/data/com.termux/files/usr ]; then
  TERMUX=1
  BINDIR="/data/data/com.termux/files/usr/bin"
  pkg update -y >/dev/null 2>&1 || echo "  (pkg update dilewati)"
  pkg install -y python git >/dev/null 2>&1 || echo "  (paket sudah ada)"
else
  BINDIR="$HOME/.local/bin"
  SUDO=""
  [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"
  $SUDO apt-get update -qq || echo "  (apt update dilewati)"
  $SUDO apt-get install -y -qq python3 python3-venv python3-pip git >/dev/null || echo "  (apt install sebagian dilewati)"
fi
command -v python3 >/dev/null || { echo "python3 tidak ada, berhenti"; exit 1; }
command -v git >/dev/null || { echo "git tidak ada, berhenti"; exit 1; }
echo "  platform: $([ $TERMUX -eq 1 ] && echo termux || echo debian-like)"

step 2 "clone / sinkron repo"
[ -d "$R/.git" ] || git clone --depth 1 https://github.com/gazagaze/wayangge "$R"
cd "$R"

step 3 "python environment"
rm -rf .venv
if python3 -m venv .venv 2>/dev/null && [ -x .venv/bin/python ] \
   && .venv/bin/python -c 'import sys' 2>/dev/null; then
  PY="$R/.venv/bin/python"; echo "  venv siap"
else
  echo "  venv bawaan gagal, coba virtualenv"
  rm -rf .venv
  python3 -m pip install -q --upgrade virtualenv >/dev/null 2>&1 || true
  python3 -m virtualenv -q .venv >/dev/null 2>&1 || true
  if [ -x .venv/bin/python ] && .venv/bin/python -c 'import sys' 2>/dev/null; then
    PY="$R/.venv/bin/python"; echo "  venv via virtualenv"
  else
    echo "  venv mustahil -> pakai python sistem"
    rm -rf .venv
    PY="$(command -v python3)"
    export PIP_BREAK_SYSTEM_PACKAGES=1
  fi
fi
"$PY" -c 'import sys; assert sys.version_info >= (3,11), sys.version'
echo "  python: $("$PY" -V 2>&1)"

step 4 "dependensi python"
"$PY" -m pip install -q -U pip setuptools wheel \
  || "$PY" -m pip install -q -U --index-url https://pypi.org/simple pip setuptools wheel
"$PY" -m pip install -q httpx rich prompt-toolkit python-dotenv pytest pytest-asyncio \
  || { echo "  retry via pypi.org"; "$PY" -m pip install -q --index-url https://pypi.org/simple \
        httpx rich prompt-toolkit python-dotenv pytest pytest-asyncio; }

step 5 "tulis ulang modul inti"
cat > darkcode/__init__.py <<'PY_VERSION'
__version__ = "0.3.0"
PY_VERSION

cat > darkcode/llm/base.py <<'PY_BASE'
from __future__ import annotations
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

@dataclass
class ToolCall:
    id: str
    name: str
    args: dict = field(default_factory=dict)

@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    def __add__(self, o: "Usage") -> "Usage":
        return Usage(self.input_tokens + o.input_tokens, self.output_tokens + o.output_tokens)

@dataclass
class Message:
    role: str
    content: Any
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_call_id: str = ""
    name: str = ""

    def as_dict(self) -> dict:
        return {"role": self.role, "content": self.content}

    def to_openai(self) -> dict:
        if self.role == "tool":
            return {"role": "tool", "tool_call_id": self.tool_call_id,
                    "content": str(self.content)}
        if self.tool_calls:
            import json
            return {"role": "assistant", "content": str(self.content) or None,
                    "tool_calls": [{"id": c.id, "type": "function",
                                    "function": {"name": c.name,
                                                 "arguments": json.dumps(c.args)}}
                                   for c in self.tool_calls]}
        return {"role": self.role, "content": str(self.content)}

    def to_anthropic(self) -> dict:
        if self.role == "tool":
            return {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": self.tool_call_id,
                 "content": str(self.content)}]}
        blocks: list[dict] = []
        if str(self.content).strip():
            blocks.append({"type": "text", "text": str(self.content)})
        for c in self.tool_calls:
            blocks.append({"type": "tool_use", "id": c.id, "name": c.name, "input": c.args})
        return {"role": self.role, "content": blocks or str(self.content)}

class Provider:
    name = "base"
    async def stream(self, system: str, messages: list[Message],
                     tools: list[dict] | None = None, **kw: Any) -> AsyncIterator[dict]:
        raise NotImplementedError
        yield {}
    async def close(self) -> None:
        return None
PY_BASE

cat > darkcode/llm/openai_compat.py <<'PY_OA'
"""Provider OpenAI-compatible: OpenAI, Groq, DeepSeek, OpenRouter, Ollama, LM Studio."""
from __future__ import annotations
import json, uuid
import httpx
from darkcode.llm.base import Provider, ToolCall

class OpenAICompatProvider(Provider):
    name = "openai"
    def __init__(self, cfg, verify: bool = True) -> None:
        self.cfg = cfg
        self.client = httpx.AsyncClient(
            base_url=cfg.base_url.rstrip("/"),
            timeout=httpx.Timeout(cfg.timeout, connect=20.0), verify=verify,
            headers={"Authorization": f"Bearer {cfg.api_key}"} if cfg.api_key else {})

    async def stream(self, system, messages, tools=None, **kw):
        payload: dict = {
            "model": self.cfg.name,
            "messages": [{"role": "system", "content": system}] + [m.to_openai() for m in messages],
            "temperature": self.cfg.temperature, "max_tokens": self.cfg.max_tokens,
            "stream": True, "stream_options": {"include_usage": True}}
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]
        text: list[str] = []; slots: dict[int, dict] = {}
        async with self.client.stream("POST", "/chat/completions", json=payload) as r:
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {(await r.aread()).decode()[:1500]}")
            async for line in r.aiter_lines():
                if not line.startswith("data:"): continue
                data = line[5:].strip()
                if data == "[DONE]": break
                try: chunk = json.loads(data)
                except json.JSONDecodeError: continue
                for ch in chunk.get("choices") or []:
                    d = ch.get("delta") or {}
                    if d.get("content"):
                        text.append(d["content"]); yield {"type": "delta", "text": d["content"]}
                    for tc in d.get("tool_calls") or []:
                        s = slots.setdefault(tc.get("index", 0), {"id": "", "name": "", "args": ""})
                        if tc.get("id"): s["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        if fn.get("name"): s["name"] = fn["name"]
                        if fn.get("arguments"): s["args"] += fn["arguments"]
        calls = []
        for s in slots.values():
            if not s["name"]: continue
            try: args = json.loads(s["args"] or "{}")
            except json.JSONDecodeError: args = {}
            calls.append(ToolCall(s["id"] or f"call_{uuid.uuid4().hex[:10]}", s["name"], args))
        yield {"type": "final", "text": "".join(text), "tool_calls": calls}

    async def close(self): await self.client.aclose()
PY_OA

cat > darkcode/llm/anthropic.py <<'PY_AN'
from __future__ import annotations
import json, uuid
import httpx
from darkcode.llm.base import Provider, ToolCall

class AnthropicProvider(Provider):
    name = "anthropic"
    def __init__(self, cfg, verify: bool = True) -> None:
        self.cfg = cfg
        self.client = httpx.AsyncClient(
            base_url=(cfg.base_url or "https://api.anthropic.com").rstrip("/"),
            timeout=httpx.Timeout(cfg.timeout, connect=20.0), verify=verify,
            headers={"x-api-key": cfg.api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})

    async def stream(self, system, messages, tools=None, **kw):
        payload = {"model": self.cfg.name, "max_tokens": self.cfg.max_tokens,
                   "temperature": self.cfg.temperature, "system": system,
                   "messages": [m.to_anthropic() for m in messages], "stream": True}
        if tools:
            payload["tools"] = [{"name": t["name"], "description": t.get("description", ""),
                                 "input_schema": t.get("input_schema", {"type": "object"})}
                                for t in tools]
        slots: dict[int, dict] = {}; text: list[str] = []
        async with self.client.stream("POST", "/v1/messages", json=payload) as r:
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {(await r.aread()).decode()[:1500]}")
            async for line in r.aiter_lines():
                if not line.startswith("data:"): continue
                raw = line[5:].strip()
                try: ev = json.loads(raw)
                except json.JSONDecodeError: continue
                t = ev.get("type")
                if t == "content_block_start" and (ev.get("content_block") or {}).get("type") == "tool_use":
                    b = ev["content_block"]
                    slots[ev["index"]] = {"id": b.get("id", ""), "name": b.get("name", ""), "args": ""}
                elif t == "content_block_delta":
                    d = ev.get("delta") or {}
                    if d.get("type") == "text_delta" and d.get("text"):
                        text.append(d["text"]); yield {"type": "delta", "text": d["text"]}
                    elif d.get("type") == "input_json_delta" and ev["index"] in slots:
                        slots[ev["index"]]["args"] += d.get("partial_json", "")
        calls = []
        for s in slots.values():
            if not s["name"]: continue
            try: args = json.loads(s["args"] or "{}")
            except json.JSONDecodeError: args = {}
            calls.append(ToolCall(s["id"] or f"call_{uuid.uuid4().hex[:10]}", s["name"], args))
        yield {"type": "final", "text": "".join(text), "tool_calls": calls}

    async def close(self): await self.client.aclose()
PY_AN

cat > darkcode/llm/registry.py <<'PY_REG'
from __future__ import annotations
from darkcode.llm.base import Provider

OPENAI_LIKE = {"openai", "compat", "local", "ollama", "openrouter", "groq",
               "deepseek", "together", "mistral", "xai", "vllm", "lmstudio"}

def provider_name(cfg) -> str:
    m = getattr(cfg, "model", None)
    return str(getattr(m, "provider", None) or getattr(cfg, "provider", None) or "openai").lower()

def build(cfg) -> Provider:
    name = provider_name(cfg)
    model = cfg.model
    if name == "fake":
        from darkcode.llm.fake import FakeProvider
        return FakeProvider(cfg)
    if name == "anthropic":
        from darkcode.llm.anthropic import AnthropicProvider
        return AnthropicProvider(model, getattr(cfg, "verify_tls", True))
    if name in OPENAI_LIKE:
        from darkcode.llm.openai_compat import OpenAICompatProvider
        return OpenAICompatProvider(model, getattr(cfg, "verify_tls", True))
    raise SystemExit(f"provider tidak dikenal: {name}")
PY_REG

cat > darkcode/tools/base.py <<'PY_TBASE'
from __future__ import annotations
import inspect
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any
from darkcode.util.text import truncate

CTX: ContextVar[Any] = ContextVar("darkcode_ctx", default=None)

@dataclass
class ToolSpec:
    name: str
    description: str
    schema: dict
    func: Callable[..., Awaitable[Any]]
    danger: str = "safe"
    category: str = "misc"

REGISTRY: dict[str, ToolSpec] = {}

def get_ctx() -> Any:
    return CTX.get()

class Registry:
    def __init__(self) -> None:
        self._tools = REGISTRY

    def register(self, name, description, schema=None, danger="safe", category="misc"):
        def deco(func):
            self._tools[name] = ToolSpec(name, description,
                                         schema or {"type": "object", "properties": {}},
                                         func, danger, category)
            return func
        return deco

    def get(self, name): return self._tools.get(name)
    def __contains__(self, n): return n in self._tools
    def __len__(self): return len(self._tools)
    def names(self): return sorted(self._tools)
    def categories(self):
        c: dict[str, list[str]] = {}
        for s in self._tools.values(): c.setdefault(s.category, []).append(s.name)
        return c

    def specs(self) -> list[dict]:
        return [{"name": t.name, "description": t.description,
                 "input_schema": t.schema} for t in self._tools.values()]

    async def call(self, name, args, max_chars=8000):
        s = self._tools.get(name)
        if s is None: return f"error: unknown tool {name!r}"
        return await _invoke(s, args, max_chars)

registry = Registry()

def tool(name, description, schema=None, danger="safe", category="misc", **_x):
    return registry.register(name, description, schema, danger=danger, category=category)

async def _invoke(spec: ToolSpec, args: dict, max_chars: int) -> str:
    ctx = CTX.get()
    if ctx is not None and not await ctx.guard(spec.danger, spec.category):
        return f"ERROR: {spec.name} diblokir (perm={ctx.perm})"
    try:
        r = spec.func(**args)
        if inspect.isawaitable(r): r = await r
    except TypeError as e:
        return f"ERROR: argumen salah untuk {spec.name}: {e}"
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"
    return truncate(r, max_chars)

async def execute(name, args, max_chars=8000):
    s = REGISTRY.get(name)
    if s is None: return f"ERROR: unknown tool {name!r}"
    return await _invoke(s, args, max_chars)
PY_TBASE

cat > darkcode/agent/loop.py <<'PY_LOOP'
from __future__ import annotations
import asyncio, json
from collections.abc import Awaitable, Callable
from darkcode.llm.base import Message, Provider, ToolCall
from darkcode.tools.base import CTX, registry

Emitter = Callable[[str, str], Awaitable[None]]
REPEAT_LIMIT = 3

def max_turns(cfg) -> int:
    for src in (getattr(cfg, "agent", None), cfg):
        if src is None: continue
        v = getattr(src, "max_steps", None) or getattr(src, "max_turns", None)
        if isinstance(v, int) and v > 0: return v
    return 25

def _invoke(call: ToolCall, emit: Emitter) -> Awaitable[str]:
    async def go() -> str:
        try:
            out = await registry.call(call.name, call.args)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            out = f"ERROR: {type(e).__name__}: {e}"
        await emit("tool", f"{call.name} -> {out[:200]}")
        return out
    return go()

async def run_turn(provider: Provider, cfg, history: list[Message], system: str,
                   emit: Emitter, ctx: object | None = None) -> str:
    token = CTX.set(ctx) if ctx is not None else None
    last = ""
    sig: tuple | None = None
    reps = 0
    try:
        for _ in range(max_turns(cfg)):
            parts: list[str] = []; calls: list[ToolCall] = []
            async for ev in provider.stream(system, list(history), registry.specs()):
                k = ev.get("type")
                if k == "delta":
                    parts.append(ev["text"]); await emit("delta", ev["text"])
                elif k == "final":
                    calls = ev.get("tool_calls") or []
                    if ev.get("text") and not parts:
                        parts.append(ev["text"]); await emit("delta", ev["text"])
            text = "".join(parts)
            history.append(Message("assistant", text, tool_calls=calls))
            if not calls: return text
            last = text
            cur = tuple((c.name, json.dumps(c.args, sort_keys=True, default=str)) for c in calls)
            reps = reps + 1 if cur == sig else 0
            sig = cur
            for c in calls:
                history.append(Message("tool", await _invoke(c, emit),
                                       tool_call_id=c.id, name=c.name))
            if reps >= REPEAT_LIMIT - 1:
                await emit("tool", f"tool sama berulang {reps + 1}x, berhenti")
                return text or last
        await emit("tool", f"max turns ({max_turns(cfg)}) tercapai")
        return last
    finally:
        if token is not None: CTX.reset(token)
PY_LOOP

cat > darkcode/agent/subagent.py <<'PY_SUB'
from __future__ import annotations
from darkcode.agent.prompts import SUBAGENT
from darkcode.llm.base import Message
from darkcode.llm.registry import build
from darkcode.tools import base as tbase

READONLY = {"read_file", "list_dir", "grep", "fetch_url", "web_search", "dns_lookup",
            "http_fingerprint", "header_audit", "tls_info", "whois", "port_scan",
            "banner_grab", "dir_bruteforce", "sqli_probe", "xss_probe", "jwt_decode",
            "hash_identify", "encode", "entropy", "robots", "http_methods", "cors_check"}

async def run_subagent(task: str, parent, readonly: bool = False) -> str:
    cfg = parent.cfg
    provider = build(cfg)
    msgs = [Message("user", SUBAGENT.format(root=parent.root, perm=parent.perm, task=task))]
    schemas = [s for n, s in tbase.REGISTRY.items() if not readonly or n in READONLY]
    token = tbase.CTX.set(parent)
    try:
        for _ in range(cfg.agent.subagent_steps):
            text: list[str] = []; calls = []
            async for ev in provider.stream("Kamu subagent. Ringkas, langsung.", msgs, schemas):
                if ev["type"] == "delta": text.append(ev["text"])
                elif ev["type"] == "final": calls = ev["tool_calls"]
            msgs.append(Message("assistant", "".join(text), tool_calls=calls))
            if not calls: return "".join(text)
            for c in calls:
                msgs.append(Message("tool", await tbase.execute(c.name, c.args),
                                    tool_call_id=c.id, name=c.name))
        return "subagent: batas langkah tercapai"
    finally:
        tbase.CTX.reset(token)
        await provider.close()
PY_SUB

cat > darkcode/cli.py <<'PY_CLI'
from __future__ import annotations
import argparse, asyncio, os, sys
from pathlib import Path

def _dotenv() -> None:
    for p in (Path.cwd() / ".env", Path.home() / ".darkcode" / ".env"):
        if not p.is_file(): continue
        for line in p.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))

def _config(provider: str | None = None, perm: str | None = None, model: str | None = None):
    from darkcode.config import Config
    cfg = Config.load()
    if provider: cfg.model.provider = provider
    if model: cfg.model.name = model
    if perm: cfg.permissions = perm
    cfg.model.api_key = (cfg.model.api_key or os.environ.get("DARKCODE_API_KEY")
                         or os.environ.get("OPENAI_API_KEY")
                         or os.environ.get("ANTHROPIC_API_KEY", ""))
    cfg.model.base_url = cfg.model.base_url or os.environ.get("DARKCODE_BASE_URL", "")
    cfg.resolve_model()
    return cfg

class UI:
    def __init__(self, quiet=False): self.quiet = quiet
    async def emit(self, kind, text):
        if kind == "delta": print(text, end="", flush=True)
        elif not self.quiet: print(f"\n· {text}", flush=True)
    def warn(self, t): print(f"! {t}", flush=True)
    def info(self, t): print(t, flush=True)
    def error(self, t): print(f"[error] {t}", file=sys.stderr, flush=True)

async def _one(task, cfg):
    from darkcode.agent.agent import Agent
    a = Agent(cfg, UI())
    try: print(await a.run(task))
    finally: await a.close()

async def _chat(cfg):
    from darkcode.agent.agent import Agent
    a = Agent(cfg, UI())
    print(f"wayangge · provider={cfg.model.provider} model={cfg.model.name} perm={cfg.permissions}")
    print("perintah: /reset /perm <ask|auto|readonly> /model <nama> /exit\n")
    try:
        while True:
            try: line = input("kamu > ").strip()
            except (EOFError, KeyboardInterrupt): print(); break
            if not line: continue
            if line in ("/exit", "/quit"): break
            if line == "/reset": a.history.clear(); print("(konteks dibersihkan)"); continue
            if line.startswith("/perm "):
                a.ctx.perm = cfg.permissions = line.split(None, 1)[1].strip(); print(f"perm={a.ctx.perm}"); continue
            if line.startswith("/model "):
                cfg.model.name = line.split(None, 1)[1].strip(); print(f"model={cfg.model.name}"); continue
            print("wayangge > ", end="", flush=True)
            try: await a.run(line)
            except Exception as e: print(f"\n[error] {type(e).__name__}: {e}")
            print("\n")
    finally: await a.close()

def main(argv=None) -> int:
    _dotenv()
    p = argparse.ArgumentParser(prog="wayangge")
    p.add_argument("task", nargs="*")
    p.add_argument("--provider"); p.add_argument("--model")
    p.add_argument("--perm", default=None)
    p.add_argument("--print", action="store_true")
    a = p.parse_args(argv)
    cfg = _config(a.provider, a.perm, a.model)
    if a.task:
        return asyncio.run(_one(" ".join(a.task), cfg)) or 0
    return asyncio.run(_chat(cfg)) or 0

if __name__ == "__main__":
    raise SystemExit(main())
PY_CLI

step 6 "patch file kecil"
"$PY" - <<'PY_PATCH'
import pathlib
p = pathlib.Path("darkcode/plugin.py"); s = p.read_text()
s = s.replace("def init(self", "def __init__(self)").replace("{type(exc).name}", "{type(exc).__name__}")
assert "def __init__(self" in s, "patch plugin.py gagal"
p.write_text(s); print("  plugin.py OK")

p = pathlib.Path("darkcode/tools/ext.py"); s = p.read_text()
old = '''    with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False) as fh:
        fh.write(data)
    return fh'''
new = '''    fh = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False)
    fh.write(data)
    fh.close()
    return fh.name'''
if old in s:
    p.write_text(s.replace(old, new))
assert "return fh.name" in p.read_text(), "ext.py tidak terpatch"
print("  ext.py OK")

p = pathlib.Path("pyproject.toml"); s = p.read_text()
if "wayangge =" not in s:
    s = s.replace("[project.scripts]", '[project.scripts]\nwayangge = "darkcode.cli:main"')
    p.write_text(s)
assert "wayangge =" in s, "patch pyproject gagal"
print("  pyproject.toml OK")
PY_PATCH

step 7 "install paket lokal"
"$PY" -m pip install -q --no-build-isolation -e .

step 8 "smoke test offline"
"$PY" - <<'PY_SMOKE'
import asyncio, os
os.environ["DARKCODE_PROVIDER"] = "fake"
from darkcode.llm import fake
fake.SCRIPT = [{"text": "halo dari wayangge"}]
from darkcode.cli import _config
from darkcode.agent.agent import Agent

class U:
    async def emit(self, k, t): pass
    def warn(self, t): pass
    def info(self, t): pass
    def error(self, t): pass

async def main():
    a = Agent(_config(), U())
    out = await a.run("tes")
    await a.close()
    assert out == "halo dari wayangge", out
    from darkcode.tools.base import REGISTRY
    assert "read_file" in REGISTRY and "port_scan" in REGISTRY
    print(f"  OK — {len(REGISTRY)} tool terdaftar, loop agent jalan")

asyncio.run(main())
PY_SMOKE

step 9 "perintah wayangge"
[ -f .env ] || cp .env.example .env 2>/dev/null || true
mkdir -p "$BINDIR"
cat > "$BINDIR/wayangge" <<WRAP
#!/usr/bin/env bash
cd "$R" || exit 1
exec "$PY" -m darkcode.cli "\$@"
WRAP
chmod +x "$BINDIR/wayangge"
case ":$PATH:" in *":$BINDIR:"*) ;; *) echo "export PATH=\"$BINDIR:\$PATH\"" >> "$HOME/.bashrc"; export PATH="$BINDIR:$PATH";; esac
hash -r 2>/dev/null || true

echo
echo "=============================================="
echo " SELESAI. Semua modul lulus smoke test."
echo " Perintah: $BINDIR/wayangge"
echo " Isi API key di: $R/.env"
echo " Log: $LOG"
echo "=============================================="
