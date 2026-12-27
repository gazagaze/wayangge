"""Rantai fallback untuk BYPASS — add-on, tidak mengubah file lain."""
from __future__ import annotations

BYPASS_CHAINS: dict[str, list[list[str]]] = {
    "bypass_waf": [["wy_waf", "wy_evade"], ["wafw00f", "wy_evade"], ["waf", "evade"], ["evade"]],
    "bypass_cloudflare": [["wy_waf", "evade"], ["origin", "hostheader"], ["cache", "evade"]],
    "bypass_akamai": [["wy_waf", "evade"], ["hostheader", "evade"], ["method", "evade"]],
    "bypass_imperva": [["wy_waf", "evade"], ["smuggle", "evade"], ["hpp", "evade"]],
    "bypass_filter": [["evade", "param"], ["encode", "param"], ["hpp", "param"]],
    "bypass_encoding": [["encode"], ["evade", "encode"], ["double_encode"]],
    "bypass_unicode": [["unicode", "encode"], ["evade", "unicode"]],
    "bypass_null_byte": [["nullbyte"], ["encode", "nullbyte"]],
    "bypass_case": [["case", "evade"], ["evade", "case"]],
    "bypass_comment": [["comment", "evade"], ["evade", "comment"]],
    "bypass_path": [["pathmut", "evade"], ["double_encode", "path"], ["path_norm"]],
    "bypass_traversal": [["pathmut"], ["double_encode", "traversal"], ["encode", "traversal"]],
    "bypass_dotdot": [["dotdot"], ["encode", "dotdot"], ["pathmut", "dotdot"]],
    "bypass_auth": [["auth_bypass"], ["method", "auth"], ["header", "auth"]],
    "bypass_2fa": [["otp", "bypass"], ["sessionfix", "bypass"], ["race", "bypass"]],
    "bypass_jwt": [["jwtattack"], ["alg_none", "jwtattack"], ["weak_secret", "jwtattack"]],
    "bypass_cors": [["cors", "origin"], ["header", "cors"], ["null_origin", "cors"]],
    "bypass_csrf": [["csrf", "token"], ["header", "csrf"], ["method", "csrf"]],
    "bypass_ratelimit": [["ratelimit", "slow"], ["xforwarded", "ratelimit"], ["rotate_ip"]],
    "bypass_anubis": [["anubis_pow"], ["pow", "solve"], ["browser", "bypass"]],
    "bypass_captcha": [["captcha", "solve"], ["browser", "bypass"], ["session", "reuse"]],
    "bypass": [["evade", "encode"], ["method", "header"], ["hpp", "param"], ["pathmut"], ["waf", "evade"]],
}

BYPASS_FOR_TECH: dict[str, list[str]] = {
    "wafed": ["bypass_waf", "bypass_cloudflare", "bypass_akamai", "bypass_imperva"],
    "cloudflare": ["bypass_cloudflare", "bypass_waf"],
    "akamai": ["bypass_akamai", "bypass_waf"],
    "imperva": ["bypass_imperva", "bypass_waf"],
    "php": ["bypass_filter", "bypass_encoding", "bypass_case", "bypass_comment"],
    "aspnet": ["bypass_filter", "bypass_encoding", "bypass_case"],
    "iis": ["bypass_path", "bypass_traversal", "bypass_dotdot"],
    "linux": ["bypass_path", "bypass_traversal"],
    "windows": ["bypass_path", "bypass_unicode"],
    "auth": ["bypass_auth", "bypass_jwt", "bypass_2fa"],
    "idp": ["bypass_auth", "bypass_jwt", "bypass_2fa", "bypass_oauth"],
    "jwt": ["bypass_jwt"],
    "oauth": ["bypass_auth", "bypass_jwt", "bypass_cors"],
    "api": ["bypass_auth", "bypass_cors", "bypass_csrf", "bypass_ratelimit"],
    "graphql": ["bypass_filter", "bypass_ratelimit"],
    "spa": ["bypass_cors", "bypass_filter", "bypass_ratelimit"],
    "lamp": ["bypass_filter", "bypass_path", "bypass_encoding"],
    "cms": ["bypass_filter", "bypass_waf", "bypass_path"],
}


def chain_for_bypass(name: str, ctx: dict | None = None):
    from darkcode.ml.enhance import fallback as _fb
    paths = BYPASS_CHAINS.get(name)
    if paths is None:
        paths = [["evade", "encode"], ["method", "header"], ["pathmut"]]
    paths = [list(p) for p in paths]
    from darkcode.ml.enhance import resolve
    paths = resolve.clean(paths)
    ctx = ctx or {}
    if ctx.get("waf"):
        paths = [["waf", "evade"] + p for p in paths] + paths
    if ctx.get("rate_limited"):
        paths = [[p[0] + "_slow"] + p[1:] if p else p for p in paths] + paths
    return _fb.Chain(name=name, paths=paths)


def bypasses_for(tech: str, ctx: dict | None = None) -> list[str]:
    t = (tech or "").lower()
    ctx = ctx or {}
    out: list[str] = []
    for key, names in BYPASS_FOR_TECH.items():
        if key in t:
            out.extend(names)
    if ctx.get("waf"):
        out.extend(["bypass_waf"])
    if ctx.get("rate_limited"):
        out.extend(["bypass_ratelimit"])
    if ctx.get("captcha"):
        out.extend(["bypass_captcha"])
    if ctx.get("auth"):
        out.extend(["bypass_auth", "bypass_2fa", "bypass_jwt"])
    seen: set[str] = set()
    result: list[str] = []
    for x in out:
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result


def all_bypasses() -> list[str]:
    return sorted(BYPASS_CHAINS)
