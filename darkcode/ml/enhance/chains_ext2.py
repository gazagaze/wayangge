"""Rantai fallback tambahan #2 — captcha, rate-limit, bypass lanjutan.
Add-on, tidak mengubah file lain.

CATATAN: 'rate_limit_test' adalah pengujian proteksi rate-limit (defensive),
BUKAN DDoS. DDoS tidak dimasukkan karena ilegal dan bukan vulnerability testing.
"""
from __future__ import annotations

EXT2_CHAINS: dict[str, list[list[str]]] = {
    # --- CAPTCHA / bot protection ---
    "captcha_bypass": [
        ["captcha_solve", "session"],
        ["browser", "session_reuse"],
        ["ocr", "captcha"],
        ["audio_captcha"],
    ],
    "captcha_recaptcha": [
        ["recaptcha_solve"],
        ["browser", "recaptcha"],
        ["token_reuse", "recaptcha"],
    ],
    "captcha_hcaptcha": [
        ["hcaptcha_solve"],
        ["browser", "hcaptcha"],
    ],
    "captcha_turnstile": [
        ["turnstile_solve"],
        ["browser", "turnstile"],
    ],
    "captcha_image": [
        ["ocr", "captcha"],
        ["captcha_solve"],
    ],
    "captcha_audio": [
        ["audio_captcha"],
        ["speech_to_text", "captcha"],
    ],
    "captcha_logic": [
        ["captcha_logic"],
        ["param", "captcha"],
    ],

    # --- Anti-bot / PoW ---
    "anubis_pow": [
        ["anubis_pow", "solve"],
        ["pow", "solve"],
        ["browser", "bypass"],
    ],
    "cloudflare_turnstile": [
        ["turnstile_solve"],
        ["browser", "turnstile"],
        ["session", "reuse"],
    ],
    "bot_detection": [
        ["browser", "fingerprint"],
        ["ua_rotate"],
        ["session", "reuse"],
    ],

    # --- Rate limit testing (DEFENSIVE, bukan DDoS) ---
    "rate_limit_test": [
        ["ratelimit", "probe"],
        ["ratelimit", "slow"],
        ["header", "xforwarded"],
    ],
    "rate_limit_bypass": [
        ["xforwarded", "ratelimit"],
        ["rotate_ip", "ratelimit"],
        ["session", "rotate"],
    ],
    "ratelimit_headers": [
        ["header", "ratelimit"],
        ["probe", "ratelimit"],
    ],

    # --- Origin / CDN bypass ---
    "origin_discovery": [
        ["origin", "dns"],
        ["crt", "origin"],
        ["subdomain", "origin"],
    ],
    "cdn_bypass": [
        ["origin", "hostheader"],
        ["origin_discovery"],
        ["dns_history", "origin"],
    ],

    # --- Encoding / obfuscation lanjutan ---
    "double_encode": [
        ["encode", "double"],
        ["evade", "double_encode"],
    ],
    "unicode_bypass": [
        ["unicode", "encode"],
        ["evade", "unicode"],
    ],
    "homoglyph": [
        ["homoglyph"],
        ["unicode", "homoglyph"],
    ],
    "utf16_bypass": [
        ["utf16", "encode"],
        ["evade", "utf16"],
    ],

    # --- Header / method bypass ---
    "xforwarded_bypass": [
        ["header", "xforwarded"],
        ["header", "xrealip"],
        ["header", "xoriginatingip"],
    ],
    "method_override": [
        ["method", "override"],
        ["header", "xhttpmethodoverride"],
        ["param", "method"],
    ],
    "verb_tampering": [
        ["method", "tamper"],
        ["verb", "tamper"],
    ],

    # --- Session / cookie ---
    "session_fixation": [
        ["sessionfix"],
        ["cookie", "tamper"],
        ["token", "reuse"],
    ],
    "cookie_tamper": [
        ["cookie", "tamper"],
        ["sessionfix"],
    ],
    "jwt_none": [
        ["jwtattack", "alg_none"],
        ["alg_none"],
    ],
    "jwt_confusion": [
        ["jwtattack", "alg_confusion"],
        ["jwtattack", "rs256_to_hs256"],
    ],

    # --- File upload bypass ---
    "upload_bypass": [
        ["upload", "bypass"],
        ["mime_tamper"],
        ["double_ext"],
        ["content_type_spoof"],
    ],
    "mime_tamper": [
        ["mime_tamper"],
        ["upload", "mime"],
    ],
    "double_extension": [
        ["double_ext"],
        ["upload", "ext"],
    ],

    # --- SSRF bypass ---
    "ssrf_bypass": [
        ["ssrf", "bypass"],
        ["dns_rebind"],
        ["redirect", "ssrf"],
        ["ipv6", "ssrf"],
    ],
    "ssrf_cloud_metadata": [
        ["ssrf", "metadata"],
        ["ssrf", "169.254.169.254"],
    ],

    # --- XSS bypass ---
    "xss_bypass": [
        ["xss", "bypass"],
        ["xss", "encode"],
        ["xss", "event_handler"],
        ["xss", "dom"],
    ],
    "xss_waf_bypass": [
        ["xss", "evade"],
        ["xss", "encode"],
        ["xss", "bypass"],
    ],

    # --- SQLi bypass ---
    "sqli_bypass": [
        ["sqli", "bypass"],
        ["sqli", "encode"],
        ["sqli", "comment"],
        ["sqli", "case"],
    ],
    "sqli_waf_bypass": [
        ["sqli", "evade"],
        ["sqli", "encode"],
        ["sqli", "bypass"],
    ],

    # --- LFI bypass ---
    "lfi_bypass": [
        ["lfi", "bypass"],
        ["lfi", "encode"],
        ["lfi", "null_byte"],
        ["lfi", "wrapper"],
    ],

    # --- Command injection bypass ---
    "rce_bypass": [
        ["rce", "bypass"],
        ["rce", "encode"],
        ["rce", "ifs"],
        ["rce", "newline"],
    ],

    # --- Path / traversal lanjutan ---
    "path_normalization_bypass": [
        ["pathmut"],
        ["encode", "path"],
        ["double_encode", "path"],
    ],
    "path_parameter": [
        ["param", "path"],
        ["pathmut"],
    ],
}


def chain_for(name: str, ctx: dict | None = None):
    """Chain untuk bypass kategori ext2."""
    from darkcode.ml.enhance import fallback as _fb

    paths = EXT2_CHAINS.get(name)
    if paths is None:
        paths = [["evade", "encode"], ["param", name], [name]]
    paths = [list(p) for p in paths]
    ctx = ctx or {}
    if ctx.get("waf"):
        paths = [["waf", "evade"] + p for p in paths] + paths
    if ctx.get("rate_limited"):
        paths = [[p[0] + "_slow"] + p[1:] if p else p for p in paths] + paths
    if ctx.get("captcha"):
        paths = [["captcha_solve"] + p for p in paths] + paths
    return _fb.Chain(name=name, paths=paths)


def all_names() -> list[str]:
    return sorted(EXT2_CHAINS)


def for_ctx(ctx: dict | None = None) -> list[str]:
    """Kembalikan kategori ext2 yang relevan dengan context."""
    ctx = ctx or {}
    out: list[str] = []
    if ctx.get("captcha"):
        out.extend(["captcha_bypass", "captcha_recaptcha", "captcha_hcaptcha",
                    "captcha_turnstile", "captcha_image", "captcha_audio"])
    if ctx.get("rate_limited"):
        out.extend(["rate_limit_test", "rate_limit_bypass", "ratelimit_headers"])
    if ctx.get("anubis"):
        out.extend(["anubis_pow"])
    if ctx.get("turnstile"):
        out.extend(["captcha_turnstile", "cloudflare_turnstile"])
    if ctx.get("cdn"):
        out.extend(["origin_discovery", "cdn_bypass"])
    if ctx.get("waf"):
        out.extend(["sqli_waf_bypass", "xss_waf_bypass", "sqli_bypass", "xss_bypass"])
    return out
