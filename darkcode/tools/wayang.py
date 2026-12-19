"""Jembatan ke skrip ~/.wayangge/bin."""
from __future__ import annotations

import asyncio
import shlex
import shutil

from darkcode.tools.base import get_ctx, tool

MAX = 20000


async def _b(name: str, args: str = "", timeout: int = 900) -> str:
    ctx = get_ctx()
    exe = shutil.which(name)
    if not exe:
        return f"ERROR: {name} tidak ada di PATH"
    proc = await asyncio.create_subprocess_exec(
        exe, *shlex.split(args), cwd=ctx.root,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        return f"ERROR: timeout {timeout}s"
    return f"[exit {proc.returncode}]\n{out.decode(errors='replace')[:MAX]}"


def _one(name: str, desc: str, timeout: int = 900, props: dict | None = None):
    schema_props = props or {
        "args": {"type": "string", "description": "argumen CLI mentah"},
        "url": {"type": "string", "description": "URL target (opsional)"},
        "target": {"type": "string", "description": "target/host (opsional)"},
    }
    @tool(f"wy_{name}", desc,
          {"type": "object", "properties": schema_props},
          danger="network", category="wayang")
    async def run(args: str = "", timeout_s: int = timeout, **kwargs) -> str:
        # gabungkan kwargs (url/target/reason/dll) ke args CLI bila args kosong
        if not args and kwargs:
            parts = []
            for k, v in kwargs.items():
                if v is None or k == "reason":
                    continue
                if isinstance(v, bool):
                    if v:
                        parts.append(f"--{k}")
                elif isinstance(v, (list, tuple)):
                    parts.extend(str(x) for x in v)
                else:
                    parts.append(str(v))
            args = " ".join(parts)
        return await _b(name, args, timeout_s)
    return run


_one("waf", "Deteksi WAF target.")
_one("origin", "Cari origin IP di balik CDN.")
_one("evade", "Buat varian request penghindar (encoding/header).")
_one("pathmut", "Mutasi path untuk bypass 403/rule.")
_one("doh", "Resolve via DNS-over-HTTPS.")
_one("recon", "Pipeline recon penuh untuk satu target.")
_one("dump", "Dump artefak target.")
_one("verify", "Verifikasi ulang temuan (kurangi false positive).")
_one("tamper", "Tulis/ambil skrip tamper sqlmap.")
_one("pf", "Variasikan payload ke banyak encoding.", 120)
_one("bet", "Uji massal daftar URL.", 900)
_one("slot", "Jalankan daftar perintah paralel.", 1800)
_one("rec", "Rekam perintah + output ke kb/raw.", 900)
_one("kb", "Query basis pengetahuan lokal.", 120)
_one("toolcheck", "Cek binary arsenal yang tersedia.", 120)


REGISTERED = ['bet', 'doh', 'dump', 'evade', 'kb', 'origin', 'pathmut', 'pf', 'rec', 'recon', 'slot', 'tamper', 'toolcheck', 'verify', 'waf']


def register_all() -> list[str]:
    return [f"wy_{n}" for n in REGISTERED]
