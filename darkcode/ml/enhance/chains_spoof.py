"""Rantai fallback untuk SPOOFING — add-on, tidak mengubah file lain.

CATATAN PENTING:
- Yang dicakup di sini adalah WEB/API spoofing (header, origin, email, DNS rebind)
  yang legal untuk lab/authorized scope.
- ARP spoof, IP spoof untuk DDoS, MAC spoof untuk bypass captive portal TIDAK
  dimasukkan — itu network-layer attack yang butuh posisi jaringan khusus dan
  sering ilegal.
"""
from __future__ import annotations

SPOOF_CHAINS: dict[str, list[list[str]]] = {
    # --- Header spoofing (web/API) ---
    "spoof_header": [
        ["header", "xforwarded"],
        ["header", "xrealip"],
        ["header", "xoriginatingip"],
        ["header", "xclientip"],
    ],
    "spoof_xforwarded_for": [
        ["header", "xforwarded_for"],
        ["header", "xforwarded"],
        ["header", "xrealip"],
    ],
    "spoof_xrealip": [
        ["header", "xrealip"],
        ["header", "xforwarded_for"],
    ],
    "spoof_forwarded": [
        ["header", "forwarded"],
        ["header", "xforwarded"],
    ],
    "spoof_host": [
        ["header", "hostheader"],
        ["hostheader"],
        ["hostheader", "internal"],
    ],
    "spoof_origin": [
        ["header", "origin"],
        ["cors", "origin"],
        ["origin", "dns"],
    ],
    "spoof_referer": [
        ["header", "referer"],
        ["header", "referrer"],
    ],
    "spoof_useragent": [
        ["ua_rotate"],
        ["header", "useragent"],
    ],
    "spoof_client_ip": [
        ["header", "xclientip"],
        ["header", "xforwarded_for"],
        ["header", "cfconnectingip"],
    ],

    # --- Origin / CDN spoof ---
    "spoof_origin_ip": [
        ["origin", "dns"],
        ["crt", "origin"],
        ["subdomain", "origin"],
    ],
    "spoof_cdn_origin": [
        ["origin", "hostheader"],
        ["origin_discovery"],
        ["dns_history", "origin"],
    ],
    "spoof_cf_origin": [
        ["header", "cfconnectingip"],
        ["origin", "dns"],
        ["cf", "origin"],
    ],

    # --- Email spoofing (password reset poisoning) ---
    "spoof_email": [
        ["email", "header"],
        ["password_reset", "poison"],
        ["hostheader", "resetpoison"],
    ],
    "spoof_reset_email": [
        ["resetpoison"],
        ["hostheader", "resetpoison"],
        ["password_reset", "poison"],
    ],
    "spoof_from_header": [
        ["email", "from"],
        ["email", "header"],
    ],
    "spoof_spf": [
        ["spf", "check"],
        ["email", "spf"],
    ],
    "spoof_dkim": [
        ["dkim", "check"],
        ["email", "dkim"],
    ],
    "spoof_dmarc": [
        ["dmarc", "check"],
        ["email", "dmarc"],
    ],

    # --- DNS spoofing / rebinding ---
    "spoof_dns": [
        ["dns_rebind"],
        ["dns", "spoof"],
    ],
    "spoof_dns_rebind": [
        ["dns_rebind"],
        ["dns_rebind", "ssrf"],
    ],
    "spoof_dns_history": [
        ["dns_history"],
        ["crt", "dns"],
    ],

    # --- HTTP request smuggling (spoofing request boundaries) ---
    "spoof_smuggle": [
        ["smuggle"],
        ["hostheader", "smuggle"],
        ["proto", "smuggle"],
    ],
    "spoof_clte": [
        ["smuggle", "clte"],
        ["smuggle", "tecl"],
    ],
    "spoof_h2": [
        ["smuggle", "h2"],
        ["http2", "smuggle"],
    ],

    # --- Method / verb spoofing ---
    "spoof_method": [
        ["method", "override"],
        ["header", "xhttpmethodoverride"],
        ["param", "method"],
    ],
    "spoof_verb": [
        ["method", "tamper"],
        ["verb", "tamper"],
    ],

    # --- Cookie / session spoofing ---
    "spoof_cookie": [
        ["cookie", "tamper"],
        ["sessionfix"],
        ["jwtattack"],
    ],
    "spoof_session": [
        ["sessionfix"],
        ["cookie", "tamper"],
        ["token", "reuse"],
    ],

    # --- Generic spoofing ---
    "spoof": [
        ["header", "xforwarded"],
        ["header", "hostheader"],
        ["header", "origin"],
        ["method", "override"],
    ],
}


# Context -> daftar spoof yang relevan
SPOOF_FOR_CTX: dict[str, list[str]] = {
    "waf":         ["spoof_header", "spoof_xforwarded_for", "spoof_xrealip",
                    "spoof_forwarded", "spoof_host", "spoof_origin"],
    "cdn":         ["spoof_origin_ip", "spoof_cdn_origin", "spoof_cf_origin"],
    "cloudflare":  ["spoof_cf_origin", "spoof_origin_ip"],
    "auth":        ["spoof_cookie", "spoof_session", "spoof_host"],
    "reset":       ["spoof_email", "spoof_reset_email", "spoof_from_header"],
    "api":         ["spoof_header", "spoof_host", "spoof_origin", "spoof_method"],
    "graphql":     ["spoof_header", "spoof_origin"],
    "spa":         ["spoof_origin", "spoof_header", "spoof_cookie"],
    "lamp":        ["spoof_header", "spoof_host", "spoof_method"],
    "iis":         ["spoof_header", "spoof_method", "spoof_verb"],
    "http2":       ["spoof_h2", "spoof_smuggle"],
    "smuggle":     ["spoof_smuggle", "spoof_clte", "spoof_h2"],
}


def chain_for_spoof(name: str, ctx: dict | None = None):
    """Chain untuk spoofing tertentu."""
    from darkcode.ml.enhance import fallback as _fb

    paths = SPOOF_CHAINS.get(name)
    if paths is None:
        paths = [["header", "xforwarded"], ["header", "hostheader"]]
    paths = [list(p) for p in paths]
    from darkcode.ml.enhance import resolve
    paths = resolve.clean(paths)
    ctx = ctx or {}
    if ctx.get("waf"):
        paths = [["waf", "evade"] + p for p in paths] + paths
    if ctx.get("rate_limited"):
        paths = [[p[0] + "_slow"] + p[1:] if p else p for p in paths] + paths
    return _fb.Chain(name=name, paths=paths)


def spoofs_for(tech: str, ctx: dict | None = None) -> list[str]:
    """Kembalikan daftar spoofing yang relevan untuk tech + context."""
    t = (tech or "").lower()
    ctx = ctx or {}
    out: list[str] = []
    for key, names in SPOOF_FOR_CTX.items():
        if key in t:
            out.extend(names)
    if ctx.get("waf"):
        out.extend(SPOOF_FOR_CTX["waf"])
    if ctx.get("cdn"):
        out.extend(SPOOF_FOR_CTX["cdn"])
    if ctx.get("auth"):
        out.extend(SPOOF_FOR_CTX["auth"])
    if ctx.get("reset"):
        out.extend(SPOOF_FOR_CTX["reset"])
    # dedup urut
    seen: set[str] = set()
    result: list[str] = []
    for x in out:
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result


def all_spoofs() -> list[str]:
    return sorted(SPOOF_CHAINS)
