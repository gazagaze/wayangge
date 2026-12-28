"""Nama yang disarankan ladder/playbook tapi bukan tool nyata -> dialihkan."""
from __future__ import annotations

from darkcode.tools.base import execute, tool

_URL = {"type": "object",
        "properties": {"url": {"type": "string"}, "target": {"type": "string"}},
        "required": ["url"]}


def _alih(nama: str, tujuan: str, ket: str, tipe: bool = False) -> None:
    if tipe:
        async def run(url: str = "", target: str = "", **kw) -> str:
            return await execute(tujuan, {"tipe": nama, "target": url or target})
    else:
        async def run(url: str = "", target: str = "", **kw) -> str:
            return await execute(tujuan, {"url": url or target})
    run.__name__ = "alih_" + nama
    tool(nama, ket, _URL, danger="network", category="compat")(run)


async def _fingerprint(url: str = "", target: str = "", **kw) -> str:
    u = url or target
    a = await execute("header_audit", {"url": u})
    b = await execute("httpx_probe", {"url": u})
    return f"[header_audit]\n{a}\n[httpx]\n{b}"


tool("http_fingerprint", "Fingerprint header + teknologi (header_audit + httpx).",
     _URL, danger="network", category="compat")(_fingerprint)

_alih("idor", "xp_run", "Uji IDOR pada parameter (xp idor).", tipe=True)
_alih("wpscan", "xp_run", "Uji permukaan WordPress (xp wp).", tipe=True)
_alih("graphql_cop", "xp_run", "Uji permukaan GraphQL (xp graphql).", tipe=True)
_alih("commix", "commix_scan", "Command injection (commix).")
_alih("x8", "arjun_params", "Parameter tersembunyi (arjun).")
_alih("nikto", "nuclei_scan", "Scan cepat template server (nuclei).")
