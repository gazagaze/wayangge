"""Rantai eksekusi: recon -> verify -> exploit -> loot. Bukan cuma urutan tool."""
from __future__ import annotations

PHASES = ("recon", "verify", "exploit", "loot")

XP = {
    "graphql": ["fuzz", "idor", "default"],
    "idp": ["jwt", "cors", "redirect"],
    "storage": ["fuzz", "idor"],
    "cms": ["fuzz", "default", "xssinject"],
    "spa": ["cors", "xssinject", "fuzz"],
    "wafed": ["hostheader", "methods", "fuzz"],
    "paramnum": ["idor", "fuzz", "default"],
    "iis": ["methods", "hostheader", "fuzz"],
    "lamp": ["fuzz", "default", "xssinject"],
    "rpc": ["rpc_deep", "fuzz", "idor"],
    "unknown": ["cors", "fuzz", "default"],
}

RECON = {"rpc": ["rpc_probe"], "default": ["http_fingerprint", "header_audit"]}


def kind(tech: str, ctx: dict | None) -> str:
    t = (tech or "").lower()
    ctx = ctx or {}
    if ctx.get("rpc") or "rpc" in t or "jsonrpc" in t or "evm" in t:
        return "rpc"
    if ctx.get("waf"):
        return "wafed"
    if ctx.get("param_kind") == "numeric":
        return "paramnum"
    for key in XP:
        if key in t:
            return key
    return "unknown"


def steps(tech: str, ctx: dict | None = None) -> list[tuple[str, str, str]]:
    """(fase, aksi, perintah siap jalan)."""
    k = kind(tech, ctx)
    out: list[tuple[str, str, str]] = []
    for tool in RECON.get(k, RECON["default"]):
        out.append(("recon", tool, f"{tool} <target>"))
    out.append(("verify", "ulang 2x", "bukti harus BERUBAH, bukan 2x exit 0"))
    for tipe in XP.get(k, XP["unknown"]):
        if tipe == "rpc_deep":
            out.append(("exploit", "rpc_deep", "rpc_probe <url> mode=deep; lalu mode=batch, mode=cors, mode=ws, mode=admin"))
        else:
            out.append(("exploit", tipe, f"bash scripts/xp.sh {tipe} <target>"))
    out.append(("loot", "simpan", "save_evidence + write_report"))
    return out


def render(tech: str, ctx: dict | None = None) -> str:
    lines = []
    for fase, aksi, cmd in steps(tech, ctx):
        lines.append(f"[{fase}] {aksi} — {cmd}")
    return "RANTAI (ikuti urutannya):" + chr(10) + chr(10).join(lines)
