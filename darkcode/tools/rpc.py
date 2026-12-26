from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from darkcode.tools.base import tool

_SCANNER = Path(__file__).resolve().parents[2] / "rpc_v2.py"


@tool(
    "rpc_scan",
    "Pindai endpoint JSON-RPC Ethereum: deteksi namespace personal/admin/miner/debug yang bocor, akun unlocked, lalu buktikan kontrol dengan mengirim tx.",
    {
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "URL RPC, mis. https://rpc.contoh.io atau http://127.0.0.1:8545"},
        },
        "required": ["url"],
    },
    danger="exec",
    category="exploit",
)
async def rpc_scan(url: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(_SCANNER), url, "--json",
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout=180)
    except asyncio.TimeoutError:
        proc.kill()
        return "ERROR: rpc_v2.py timeout 180s"
    if not out:
        return f"ERROR: rpc_v2.py exit {proc.returncode}: {err.decode()[:400]}"
    try:
        d = json.loads(out.decode())
    except json.JSONDecodeError:
        return f"ERROR: output bukan JSON: {out.decode()[:400]}"
    f = d.get("findings", [])
    lines = [f"url={d.get('url')} ws={'buka' if d.get('ws_upgrade') else 'tutup'} temuan={len(f)}"]
    lines += [f"  sev={x['severity']} ml={x['ml']} {x['method']} ({x['category']})" for x in f]
    e = d.get("exploit")
    if e:
        lines.append(f"AKUN UNLOCKED: {e['account']}")
        lines.append(f"TX TERKIRIM: {e['tx']}" if e.get("tx") else "kirim gagal")
    return "\n".join(lines)
