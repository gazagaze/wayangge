"""Konteks -> bucket dua tingkat: coarse (transfer) + hash (spesialisasi)."""
from __future__ import annotations

import hashlib
import re

NB = 48
_FALLBACK = ["git", "env", "cors", "idor", "jwtattack", "blob", "fuzz", "listing",
             "backup", "lfi", "rce", "ssti", "xxe", "crlf", "race", "smuggle", "proto", "rpc_methods", "rpc_admin", "rpc_leak", "rpc_cors", "rpc_batch", "rpc_ratelimit", "rpc_ws",
             "ldap", "xpath", "log4shell", "actuator", "saml", "websocket", "hpp", "otp", "resetpoison", "sessionfix", "dangling", "csv", "wp", "ci", "smtp"]

COARSE = [
    (("wordpress", "drupal", "joomla", "cms"), "cms"),
    (("iis", "aspnet", "asp", "aspx", "webforms"), "iis"),
    (("azure", "b2c", "aad", "oauth", "saml", "oidc", "keycloak", "idp"), "idp"),
    (("jira", "confluence", "atlassian"), "atlassian"),
    (("angular", "react", "vue", "spa", "next"), "spa"),
    (("nginx", "apache", "php", "lamp"), "lamp"),
    (("s3", "blob", "bucket", "storage", "minio"), "storage"),
    (("graphql", "gql"), "graphql"),
    (("jsonrpc", "web3", "evm", "geth", "erigon", "reth", "solana", "rpc", "chain"), "chain"),
]

def tokens(tech: str) -> list[str]:
    return sorted({t for t in re.split(r"[^a-z0-9]+", (tech or "").lower()) if len(t) > 2})

def coarse(tech: str, ctx: dict | None = None) -> str:
    t = (tech or "").lower()
    for names, bk in COARSE:
        if any(x in t for x in names):
            return bk
    if t in ("wafed", "paramnum", "unknown"):
        return t
    ctx = ctx or {}
    srv = (ctx.get("server") or "").lower()
    if "iis" in srv or "microsoft" in srv:
        return "iis"
    if "nginx" in srv or "apache" in srv:
        return "lamp"
    if ctx.get("waf"):
        return "wafed"
    if ctx.get("param_kind") == "numeric":
        return "paramnum"
    return "unknown"

def bucket(tech: str, ctx: dict | None = None) -> str:
    """Kasar: coarse + hash field kategorikal saja. Nama server tidak di-hash."""
    ctx = ctx or {}
    key = "|".join((str(ctx.get("param_kind") or "-"),
                    "w" if ctx.get("waf") else "-", str(ctx.get("resp") or "-"),
                    "a" if ctx.get("auth") else "-"))
    h = int(hashlib.blake2s(key.encode(), digest_size=2).hexdigest(), 16) % 64
    return f"{coarse(tech, ctx)}:{h:02d}"

def global_bucket() -> str:
    return "_g"
