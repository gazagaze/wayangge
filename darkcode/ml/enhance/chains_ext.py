"""Rantai fallback tambahan — add-on, tidak mengubah fallback.py."""
from __future__ import annotations

CHAINS_EXT: dict[str, list[list[str]]] = {
    # Injection
    "sqli_probe": [["param", "sqli_probe"], ["arjun_params", "sqli"], ["sqlmap"]],
    "nosql": [["param", "nosql"], ["arjun_params", "nosql"], ["api_discover", "nosql"]],
    "ssti": [["param", "ssti"], ["fuzz", "ssti"], ["arjun_params", "ssti"]],
    "xxe": [["upload", "xxe"], ["param", "xxe"], ["fuzz", "xxe"]],
    "deser": [["param", "deser"], ["fuzz", "deser"], ["ssti", "deser"]],
    "crlf": [["param", "crlf"], ["hostheader", "crlf"], ["fuzz", "crlf"]],
    "ldap": [["param", "ldap"], ["fuzz", "ldap"]],
    "xpath": [["param", "xpath"], ["fuzz", "xpath"]],
    "log4shell": [["param", "log4shell"], ["header", "log4shell"], ["fuzz", "log4shell"]],
    # File/path
    "lfi_scan": [["param", "lfi"], ["fuzz", "lfi"], ["lfi_scan"]],
    "backup": [["secret", "backup"], ["fuzz", "backup"], ["listing", "backup"]],
    "git": [["git"], ["secret", "git"], ["fuzz", "git"]],
    "env": [["env"], ["secret", "env"], ["fuzz", "env"]],
    "listing": [["listing"], ["fuzz", "listing"], ["dir", "listing"]],
    "csv": [["csv"], ["param", "csv"], ["fuzz", "csv"]],
    # Auth/session
    "oauth": [["redirect", "oauth"], ["api", "oauth"], ["token", "oauth"]],
    "saml": [["saml"], ["token", "saml"], ["redirect", "saml"]],
    "otp": [["otp"], ["param", "otp"], ["sessionfix", "otp"]],
    "resetpoison": [["resetpoison"], ["hostheader", "resetpoison"], ["param", "resetpoison"]],
    "sessionfix": [["sessionfix"], ["token", "sessionfix"], ["csrf", "sessionfix"]],
    "csrf": [["csrf"], ["param", "csrf"], ["method", "csrf"]],
    "token": [["token"], ["api", "token"], ["secret", "token"]],
    "redirect": [["redirect"], ["param", "redirect"], ["hostheader", "redirect"]],
    # API/SPA
    "api": [["api_discover", "api"], ["swagger", "api"], ["param", "api"]],
    "massassign": [["massassign"], ["api", "massassign"], ["param", "massassign"]],
    "param": [["arjun_params"], ["paramspider"], ["param"]],
    "swagger": [["swagger"], ["api_discover", "swagger"], ["fuzz", "swagger"]],
    "fuzz": [["fuzz"], ["dir"], ["ffuf"]],
    # WAF/cache
    "waf": [["wy_waf", "wy_evade"], ["wafw00f"], ["waf"]],
    "smuggle": [["smuggle"], ["hostheader", "smuggle"], ["proto", "smuggle"]],
    "cache": [["cache"], ["hostheader", "cache"], ["fuzz", "cache"]],
    "hostheader": [["hostheader"], ["method", "hostheader"], ["param", "hostheader"]],
    "hpp": [["hpp"], ["param", "hpp"], ["fuzz", "hpp"]],
    "method": [["method"], ["param", "method"], ["api", "method"]],
    "proto": [["proto"], ["param", "proto"], ["fuzz", "proto"]],
    # Storage/CORS
    "blob": [["blob"], ["storage", "blob"], ["api", "blob"]],
    "cors": [["cors"], ["api", "cors"], ["header", "cors"]],
    "secret": [["secret"], ["git", "secret"], ["env", "secret"]],
    # Upload/misc
    "race": [["race"], ["param", "race"], ["fuzz", "race"]],
    "websocket": [["websocket"], ["api", "websocket"], ["param", "websocket"]],
    "dangling": [["dangling"], ["subfinder", "dangling"], ["takeover", "dangling"]],
    "takeover": [["takeover"], ["subfinder", "takeover"], ["dangling", "takeover"]],
    "actuator": [["actuator"], ["fuzz", "actuator"], ["api", "actuator"]],
    "smtp": [["smtp"], ["port_scan", "smtp"]],
    "wp": [["wp"], ["cms", "wp"], ["fuzz", "wp"]],
    "ci": [["ci"], ["cms", "ci"], ["fuzz", "ci"]],
    # JSON-RPC
    "rpc_methods": [["rpc_methods"], ["rpc_ws", "rpc_methods"], ["api", "rpc_methods"]],
    "rpc_admin": [["rpc_admin"], ["rpc_methods", "rpc_admin"], ["rpc_ws", "rpc_admin"]],
    "rpc_leak": [["rpc_leak"], ["rpc_methods", "rpc_leak"], ["rpc_batch", "rpc_leak"]],
    "rpc_cors": [["rpc_cors"], ["rpc_methods", "rpc_cors"], ["api", "rpc_cors"]],
    "rpc_batch": [["rpc_batch"], ["rpc_methods", "rpc_batch"], ["rpc_ws", "rpc_batch"]],
    "rpc_ratelimit": [["rpc_ratelimit"], ["rpc_methods", "rpc_ratelimit"]],
    "rpc_ws": [["rpc_ws"], ["websocket", "rpc_ws"], ["rpc_methods", "rpc_ws"]],
    # Recon
    "port_scan": [["naabu_scan"], ["port_scan"], ["rustscan"]],
    "content_discovery": [["dir"], ["ffuf"], ["fuzz"]],
    "crawl": [["katana"], ["hakrawler"], ["crawl"]],
    "api_discovery": [["api_discover"], ["swagger"], ["param"]],
    "fingerprint": [["whatweb"], ["httpx_probe"], ["wy_browse"]],
}


def chain_for(vuln: str, ctx: dict | None = None):
    from darkcode.ml.enhance import fallback as _fb
    paths = CHAINS_EXT.get(vuln)
    if paths is None:
        paths = _fb.DEFAULT_CHAINS.get(vuln, [["param", vuln], [vuln]])
    paths = [list(p) for p in paths]
    from darkcode.ml.enhance import resolve
    paths = resolve.clean(paths)
    ctx = ctx or {}
    if ctx.get("waf"):
        paths = [["waf", "evade"] + p for p in paths] + paths
    if ctx.get("rate_limited"):
        paths = [[p[0] + "_slow"] + p[1:] if p else p for p in paths] + paths
    return _fb.Chain(name=vuln, paths=paths)


def all_vulns() -> list[str]:
    from darkcode.ml.enhance import fallback as _fb
    return sorted(set(CHAINS_EXT) | set(_fb.DEFAULT_CHAINS))
