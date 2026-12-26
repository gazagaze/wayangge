"""Fallback path: kalau jalan A gagal, coba B/C/D. Add-on, tidak ubah loop.py."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Attempt:
    tool: str
    ok: bool
    detail: str = ""


@dataclass
class Chain:
    """Rantai fallback: urutan teknik yang dicoba sampai satu berhasil."""
    name: str
    paths: list[list[str]] = field(default_factory=list)
    attempts: list[Attempt] = field(default_factory=list)

    def next_path(self) -> list[str] | None:
        """Ambil path berikutnya yang belum dicoba."""
        for path in self.paths:
            if not any(a.tool in path and not a.ok for a in self.attempts):
                return path
        return None

    def record(self, tool: str, ok: bool, detail: str = "") -> None:
        self.attempts.append(Attempt(tool, ok, detail))

    def exhausted(self) -> bool:
        return self.next_path() is None

    def summary(self) -> dict:
        return {
            "name": self.name,
            "attempts": [(a.tool, a.ok, a.detail) for a in self.attempts],
            "exhausted": self.exhausted(),
        }


# Rantai default: dari yang paling murah ke paling mahal
DEFAULT_CHAINS: dict[str, list[list[str]]] = {
    "sqli": [
        ["param", "sqli_probe"],
        ["arjun_params", "sqli"],
        ["sqlmap", "sqli"],
    ],
    "xss": [
        ["kxss", "xss"],
        ["dalfox", "xss"],
        ["xssinject"],
    ],
    "lfi": [
        ["param", "lfi"],
        ["fuzz", "lfi"],
        ["lfi_scan"],
    ],
    "upload": [
        ["upload", "upload"],
        ["param", "upload"],
        ["fuzz", "upload"],
    ],
    "ssrf": [
        ["param", "ssrf"],
        ["arjun_params", "ssrf"],
        ["ssrf_scan"],
    ],
    "rce": [
        ["param", "rce"],
        ["ssti", "rce"],
        ["deser", "rce"],
    ],
    "graphql": [
        ["graphql", "graphql"],
        ["api_discover", "graphql"],
        ["nosql", "graphql"],
    ],
    "idor": [
        ["param", "idor"],
        ["api", "idor"],
        ["massassign", "idor"],
    ],
    "jwtattack": [
        ["token", "jwtattack"],
        ["jwtattack"],
        ["oauth", "jwtattack"],
    ],
}


def chain_for(vuln: str, ctx: dict | None = None) -> Chain:
    """Bikin Chain fallback untuk vuln tertentu. Context bisa menambah path."""
    paths = list(DEFAULT_CHAINS.get(vuln, [["param", vuln], [vuln]]))
    ctx = ctx or {}
    if ctx.get("waf"):
        paths = [["waf", "evade"] + p for p in paths] + paths
    if ctx.get("rate_limited"):
        paths = [[p[0] + "_slow"] + p[1:] if p else p for p in paths] + paths
    return Chain(name=vuln, paths=paths)
