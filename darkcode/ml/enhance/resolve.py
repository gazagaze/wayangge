"""Petakan token rantai ke teknik yang benar-benar punya skrip xp.d."""
from __future__ import annotations

import pathlib

XPD = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "xp.d"

ALIAS = {
    "fingerprint": "waf",
    "header": "hostheader",
    "forwarded": "hostheader",
    "xforwarded_for": "hostheader",
    "xrealip": "hostheader",
    "xclientip": "hostheader",
    "xoriginatingip": "hostheader",
    "cfconnectingip": "hostheader",
    "cf": "hostheader",
    "poison": "hostheader",
    "referer": "hostheader",
    "referrer": "hostheader",
    "useragent": "hostheader",
    "ua_rotate": "hostheader",
    "spoof": "hostheader",
    "slow": "hostheader",
    "rotate": "hostheader",
    "auth": "idor",
    "bypass": "waf",
    "check": "waf",
    "probe": "waf",
    "path": "waf",
    "traversal": "waf",
    "homoglyph": "waf",
    "utf16": "waf",
    "recaptcha": "waf",
    "hcaptcha": "waf",
    "turnstile": "waf",
    "recaptcha_solve": "waf",
    "hcaptcha_solve": "waf",
    "turnstile_solve": "waf",
    "speech_to_text": "waf",
    "captcha_logic": "waf",
    "email": "resetpoison",
    "from": "resetpoison",
    "password_reset": "resetpoison",
    "spf": "smtp",
    "dkim": "smtp",
    "dmarc": "smtp",
    "null_origin": "cors",
    "origin_discovery": "takeover",
    "subdomain": "takeover",
    "internal": "ssrf",
    "169.254.169.254": "ssrf",
    "dom": "xss",
    "event_handler": "xss",
    "wrapper": "lfi",
    "null_byte": "lfi",
    "ext": "upload",
    "mime": "upload",
    "double": "upload",
    "ifs": "rce",
    "newline": "rce",
    "alg_confusion": "jwtattack",
    "rs256_to_hs256": "jwtattack",
    "token_reuse": "jwtattack",
    "session_reuse": "sessionfix",
    "wy_bet": "waf",
    "wafw00f": "waf",
    "wy_evade": "waf",
    "wy_waf": "waf",
    "evade": "waf", "encode": "waf", "double_encode": "waf", "unicode": "waf",
    "case": "waf", "comment": "waf", "nullbyte": "waf", "dotdot": "waf",
    "path_norm": "waf", "pathmut": "waf", "pow": "waf", "solve": "waf",
    "anubis_pow": "waf", "browser": "waf", "captcha": "waf", "ocr": "waf",
    "audio_captcha": "waf", "captcha_solve": "waf", "ratelimit": "hostheader",
    "rotate_ip": "hostheader", "xforwarded": "hostheader", "override": "method",
    "verb": "method", "tamper": "method", "xhttpmethodoverride": "method",
    "cookie": "token", "reuse": "token", "session": "token",
    "auth_bypass": "idor", "alg_none": "jwtattack", "weak_secret": "jwtattack",
    "dns_rebind": "takeover", "dns_history": "takeover", "crt": "takeover",
    "dns": "takeover", "origin": "takeover", "h2": "smuggle", "http2": "smuggle",
    "clte": "smuggle", "tecl": "smuggle", "mime_tamper": "upload",
    "double_ext": "upload", "content_type_spoof": "upload", "ipv6": "ssrf",
    "metadata": "ssrf",
}


def _have(tok: str) -> bool:
    return (XPD / f"{tok}.sh").is_file()


def resolve(tok: str) -> str:
    tok = (tok or "").strip().lower()
    if not tok:
        return ""
    if _have(tok):
        return tok
    alt = ALIAS.get(tok, "")
    return alt if alt and _have(alt) else ""


def clean(paths: list[list[str]]) -> list[list[str]]:
    out: list[list[str]] = []
    for path in paths:
        seq: list[str] = []
        for tok in path:
            t = resolve(tok)
            if t and (not seq or seq[-1] != t):
                seq.append(t)
        if seq and seq not in out:
            out.append(seq)
    return out


def unknown(paths: list[list[str]]) -> list[str]:
    return sorted({t for p in paths for t in p if t and not resolve(t)})
