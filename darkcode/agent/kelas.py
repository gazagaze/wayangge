"""Sumber tunggal kelas bug: teknik xp, tipe verify, fase, afinitas tech, payload."""
from __future__ import annotations

PHASE = ("fp", "probe", "inject", "leak", "exploit", "loot")

KELAS: dict[str, dict] = {
    "git":       {"xp": "git", "verify": "git_exposure", "phase": "leak", "tech": ("lamp", "spa", "unknown")},
    "env":       {"xp": "env", "verify": "env_exposure", "phase": "leak", "tech": ("lamp", "unknown")},
    "backup":    {"xp": "backup", "verify": "backup_file", "phase": "leak", "tech": ("unknown", "lamp")},
    "listing":   {"xp": "listing", "verify": "dir_listing", "phase": "leak", "tech": ("unknown", "lamp")},
    "secret":    {"xp": "secret", "verify": None, "phase": "leak", "tech": ("spa", "cms", "storage")},
    "swagger":   {"xp": "swagger", "verify": None, "phase": "probe", "tech": ("api", "spa", "idp")},
    "api":       {"xp": "api", "verify": None, "phase": "probe", "tech": ("spa", "idp", "graphql")},
    "graphql":   {"xp": "graphql", "verify": None, "phase": "probe", "tech": ("graphql", "spa")},
    "param":     {"xp": "param", "verify": None, "phase": "probe", "tech": ("lamp", "spa", "unknown")},
    "fuzz":      {"xp": "fuzz", "verify": None, "phase": "probe", "tech": ("unknown", "lamp")},
    "method":    {"xp": "method", "verify": None, "phase": "probe", "tech": ("iis", "wafed", "api")},
    "cors":      {"xp": "cors", "verify": "cors", "phase": "inject", "tech": ("api", "idp", "spa")},
    "crlf":      {"xp": "crlf", "verify": "crlf", "phase": "inject", "tech": ("iis", "wafed", "unknown")},
    "hostheader":{"xp": "hostheader", "verify": "hostheader", "phase": "inject", "tech": ("wafed", "cache", "lamp")},
    "cache":     {"xp": "cache", "verify": None, "phase": "inject", "tech": ("wafed", "cache")},
    "redirect":  {"xp": "redirect", "verify": "open_redirect", "phase": "inject", "tech": ("idp", "spa", "unknown")},
    "xss":       {"xp": "xss", "verify": "xss", "phase": "inject", "tech": ("lamp", "cms", "spa"), "param": "q",
                  "payload": ["<svg onload=alert(1)>", '"><img src=x onerror=alert(1)>', "javascript:alert(1)"]},
    "xssinject": {"xp": "xssinject", "verify": "xss", "phase": "inject", "tech": ("lamp", "cms"), "param": "q"},
    "sqli":      {"xp": "sqli", "verify": "sqli_error", "phase": "inject", "tech": ("lamp", "paramnum"), "param": "id"},
    "nosql":     {"xp": "nosql", "verify": None, "phase": "inject", "tech": ("spa", "graphql"), "param": "id"},
    "ssti":      {"xp": "ssti", "verify": None, "phase": "inject", "tech": ("lamp", "spa"), "param": "q"},
    "csrf":      {"xp": "csrf", "verify": None, "phase": "inject", "tech": ("lamp", "cms")},
    "clickjack": {"xp": "clickjack", "verify": None, "phase": "inject", "tech": ("unknown", "spa")},
    "lfi":       {"xp": "lfi", "verify": "lfi", "phase": "exploit", "tech": ("lamp", "cms"), "param": "file"},
    "rce":       {"xp": "rce", "verify": None, "phase": "exploit", "tech": ("lamp", "cms"), "param": "cmd"},
    "ssrf":      {"xp": "ssrf", "verify": "ssrf", "phase": "exploit", "tech": ("spa", "api"), "param": "url"},
    "upload":    {"xp": "upload", "verify": None, "phase": "exploit", "tech": ("lamp", "cms")},
    "xxe":       {"xp": "xxe", "verify": None, "phase": "exploit", "tech": ("api", "lamp")},
    "deser":     {"xp": "deser", "verify": None, "phase": "exploit", "tech": ("java", "lamp")},
    "smuggle":   {"xp": "smuggle", "verify": None, "phase": "exploit", "tech": ("wafed", "iis")},
    "proto":     {"xp": "proto", "verify": None, "phase": "exploit", "tech": ("spa", "node")},
    "massassign":{"xp": "massassign", "verify": None, "phase": "exploit", "tech": ("api", "spa")},
    "race":      {"xp": "race", "verify": None, "phase": "exploit", "tech": ("api", "storage")},
    "jwtattack": {"xp": "jwtattack", "verify": None, "phase": "exploit", "tech": ("idp", "api")},
    "token":     {"xp": "token", "verify": None, "phase": "exploit", "tech": ("idp", "spa")},
    "oauth":     {"xp": "oauth", "verify": None, "phase": "exploit", "tech": ("idp",)},
    "brute":     {"xp": "brute", "verify": "default_creds", "phase": "exploit", "tech": ("idp", "iis")},
    "blob":      {"xp": "blob", "verify": None, "phase": "leak", "tech": ("storage", "aws")},
    "takeover":  {"xp": "takeover", "verify": None, "phase": "leak", "tech": ("unknown",)},
    "waf":       {"xp": "waf", "verify": None, "phase": "fp", "tech": ("wafed",)},
}

URUT_FASE = {f: i for i, f in enumerate(PHASE)}


def definisi(nama: str) -> dict:
    return KELAS.get(nama, {})


def punya_verify(nama: str) -> bool:
    return bool(KELAS.get(nama, {}).get("verify"))


def payload(nama: str) -> list[str]:
    return list(KELAS.get(nama, {}).get("payload") or [])


def kandidat(tech: str = "", fase: str | None = None, done=()) -> list[str]:
    t = (tech or "").lower()
    d = set(done or ())
    baris = []
    for nama, k in KELAS.items():
        if nama in d:
            continue
        if fase and k["phase"] != fase:
            continue
        af = 0
        for i, tk in enumerate(k.get("tech") or ()):
            if tk and tk in t:
                af = 3 - min(i, 2)
                break
        if not af and "unknown" not in (k.get("tech") or ()) and t:
            continue
        baris.append((-af, URUT_FASE.get(k["phase"], 9), nama))
    baris.sort()
    return [n for _, _, n in baris]


BUCKET = (
    (("php", "laravel", "symfony", "codeigniter", "lamp", "apache", "nginx"), "lamp"),
    (("wordpress", "drupal", "joomla", "cms"), "cms"),
    (("iis", "aspnet", "asp", "aspx", "webforms"), "iis"),
    (("azure", "b2c", "aad", "oauth", "saml", "oidc", "keycloak"), "idp"),
    (("angular", "react", "vue", "spa", "next"), "spa"),
    (("graphql", "gql"), "graphql"),
    (("s3", "blob", "bucket", "minio", "storage"), "storage"),
    (("cloudflare", "akamai", "imperva", "sucuri", "waf"), "wafed"),
    (("java", "spring", "jsp", "struts"), "java"),
    (("node", "express"), "node"),
    (("aws", "cloudfront"), "aws"),
)


def bucket(tech: str) -> str:
    t = (tech or "").lower()
    for kata, b in BUCKET:
        if any(k in t for k in kata):
            return b
    return ""


KATA = {
    "xss": ("xss", "cross site", "script", "reflected", "stored"),
    "sqli": ("sqli", "sql injection", "sql", "blind"),
    "ssrf": ("ssrf", "server side request"),
    "lfi": ("lfi", "traversal", "path traversal", "file inclusion"),
    "rce": ("rce", "command injection", "remote code"),
    "idor": ("idor", "insecure direct", "object reference"),
    "redirect": ("open redirect", "redirect"),
    "cors": ("cors",),
    "jwtattack": ("jwt", "alg none", "token forge"),
    "oauth": ("oauth", "sso", "saml"),
    "upload": ("upload", "file upload"),
    "ssti": ("ssti", "template injection"),
    "xxe": ("xxe", "xml external"),
    "deser": ("deserial", "deserialize"),
    "smuggle": ("smuggl", "request smuggling"),
    "massassign": ("mass assign", "massassign"),
    "race": ("race condition", "race"),
    "crlf": ("crlf", "header injection"),
    "hostheader": ("host header", "hostheader"),
    "cache": ("cache poison", "web cache"),
    "graphql": ("graphql",),
    "blob": ("bucket", "blob", "s3"),
    "secret": ("secret", "api key", "kredensial", "credential"),
    "takeover": ("takeover", "subdomain takeover"),
    "brute": ("brute", "password guess", "credential stuffing"),
}


def dari_teks(teks: str) -> list[str]:
    t = (teks or "").lower()
    hasil = []
    for kelas, kata in KATA.items():
        if kelas in KELAS and any(k in t for k in kata):
            hasil.append(kelas)
    return hasil


# --- adaptor: sumber kanonik adalah hunt/attack.py -------------------------
def _dari_attack() -> dict:
    """Nama kelas nyata diambil dari SEV (dipakai hunt/attack), lalu dilengkapi resolve."""
    try:
        from darkcode.hunt.attack import SEV
    except Exception:
        return {}
    hasil = {}
    for nama in SEV:
        hasil[nama] = {"xp": nama, "verify": None, "phase": "inject", "tech": ("unknown",)}
    try:
        from darkcode.ml.enhance.resolve import resolve as _res
        for nama in list(hasil):
            r = _res(nama)
            if r:
                hasil[nama]["xp"] = r
    except Exception:
        pass
    return hasil


_ASLI = dict(KELAS)
for _k, _v in _dari_attack().items():
    KELAS.setdefault(_k, _v)

# --- runtime patch: lengkapi KELAS dari PRIOR (PATCH R) ---
try:
    from darkcode.ml.prior import PRIOR as _PRIOR_HILANG
    _semua_prior = set()
    for _c, _d in _PRIOR_HILANG.items():
        _semua_prior.update(_d.keys())
    _FITUR_BENAR = {
        "actuator": {"phase": "leak", "tech": ("java", "api", "unknown")},
        "ci": {"phase": "leak", "tech": ("cms", "unknown")},
        "csv": {"phase": "leak", "tech": ("lamp", "unknown")},
        "hpp": {"phase": "inject", "tech": ("lamp", "wafed", "unknown")},
        "ldap": {"phase": "inject", "tech": ("unknown",)},
        "log4shell": {"phase": "exploit", "tech": ("java", "unknown")},
        "otp": {"phase": "inject", "tech": ("idp", "unknown")},
        "resetpoison": {"phase": "exploit", "tech": ("idp", "unknown")},
        "rpc_admin": {"phase": "leak", "tech": ("chain", "unknown")},
        "rpc_batch": {"phase": "probe", "tech": ("chain", "unknown")},
        "rpc_cors": {"phase": "probe", "tech": ("chain", "unknown")},
        "rpc_leak": {"phase": "leak", "tech": ("chain", "unknown")},
        "rpc_methods": {"phase": "probe", "tech": ("chain", "unknown")},
        "rpc_ratelimit": {"phase": "probe", "tech": ("chain", "unknown")},
        "saml": {"phase": "exploit", "tech": ("idp", "unknown")},
        "sessionfix": {"phase": "exploit", "tech": ("idp", "unknown")},
        "websocket": {"phase": "probe", "tech": ("unknown",)},
        "wp": {"phase": "leak", "tech": ("cms",)},
        "xpath": {"phase": "inject", "tech": ("unknown",)},
    }
    for _t in _semua_prior:
        if _t not in KELAS:
            _f = _FITUR_BENAR.get(_t, {"phase": "probe", "tech": ("unknown",)})
            KELAS[_t] = {"xp": _t, "verify": None, "phase": _f["phase"],
                         "tech": _f["tech"]}
except Exception:
    pass
