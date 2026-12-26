"""Pencarian celah sistematis dari fingerprint. Add-on, tidak mengubah prior.py."""
from __future__ import annotations

# Peta tech -> daftar teknik yang relevan (add-on, tidak menggantikan PRIOR)
TECH_VULNS: dict[str, list[str]] = {
    "lamp":      ["sqli", "xss", "lfi", "upload", "csrf", "ssti", "xxe", "rce"],
    "php":       ["sqli", "xss", "lfi", "upload", "rce", "ssti", "deser"],
    "cms":       ["swagger", "secret", "param", "fuzz", "wp", "ci", "git", "upload"],
    "wordpress": ["wp", "upload", "sqli", "xss", "secret", "backup"],
    "iis":       ["method", "param", "sqli", "xssinject", "xxe", "deser"],
    "idp":       ["oauth", "saml", "jwtattack", "redirect", "token", "otp", "sessionfix"],
    "graphql":   ["graphql", "nosql", "ssrf", "idor", "massassign", "param"],
    "storage":   ["blob", "secret", "cors", "ssrf"],
    "api":       ["idor", "massassign", "nosql", "graphql", "jwtattack", "param"],
    "spa":       ["api", "graphql", "param", "nosql", "proto", "massassign", "idor"],
    "chain":     ["rpc_methods", "rpc_admin", "rpc_leak", "rpc_cors", "rpc_batch"],
    "wafed":     ["waf", "cache", "hostheader", "smuggle", "method", "proto"],
    "unknown":   ["git", "env", "cors", "fuzz", "param", "swagger", "lfi", "idor",
                  "backup", "rce", "ssti", "xxe"],
}


def candidates_for(tech: str, ctx: dict | None = None) -> list[str]:
    """Kembalikan daftar teknik yang relevan untuk tech + context."""
    t = (tech or "").lower()
    ctx = ctx or {}
    out: list[str] = []

    for key, vulns in TECH_VULNS.items():
        if key in t:
            out.extend(vulns)

    # Context mengubah kandidat
    if ctx.get("waf"):
        out.extend(["waf", "smuggle", "cache", "hostheader"])
    if ctx.get("param_kind") == "numeric":
        out.extend(["sqli", "nosql", "param"])
    if ctx.get("auth"):
        out.extend(["sessionfix", "otp", "resetpoison", "csrf"])
    if ctx.get("graphql"):
        out.extend(["graphql", "nosql", "idor"])

    # Dedup urut
    seen: set[str] = set()
    result: list[str] = []
    for x in out:
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result or TECH_VULNS["unknown"]


def score_candidate(tech: str, tool: str, ctx: dict | None = None) -> float:
    """Skor 0..1 — seberapa relevan tool untuk tech."""
    vulns = candidates_for(tech, ctx)
    if tool in vulns:
        return 1.0 - vulns.index(tool) / max(len(vulns), 1) * 0.5
    return 0.1
