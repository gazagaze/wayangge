"""Jembatan ML -> tool nyata: ranking teknik diubah jadi nama tool yang bisa dipanggil."""
from __future__ import annotations

from darkcode.agent.kelas import bucket

import re

from darkcode.ml import core

from darkcode.tools.base import REGISTRY, get_ctx, tool

# teknik -> tool yang benar-benar ada. Diperiksa terhadap REGISTRY saat dipakai.
_ALIAS = {
    "api": ["arjun_params", "http_methods"], "backup": ["dir_bruteforce"],
    "blob": ["dir_bruteforce", "http_methods"], "cache": ["header_audit", "http_methods"],
    "clickjack": ["header_audit"], "cors": ["cors_check"], "crlf": ["http_methods"],
    "csrf": ["xsrfprobe_scan"], "deser": ["nuclei_scan"], "env": ["dir_bruteforce", "trufflehog_scan"],
    "fuzz": ["dir_bruteforce", "arjun_params"], "graphql": ["nuclei_scan", "arjun_params"],
    "hostheader": ["header_audit", "http_methods"], "idor": ["http_methods", "nuclei_scan"],
    "jwtattack": ["jwt_tool_run", "jwt_forge", "jwt_decode"], "lfi": ["nuclei_scan", "dir_bruteforce"],
    "listing": ["dir_bruteforce"], "massassign": ["nuclei_scan"], "method": ["http_methods"],
    "nosql": ["nuclei_scan"], "oauth": ["nuclei_scan"], "proto": ["http_methods"],
    "redirect": ["http_methods", "nuclei_scan"], "secret": ["trufflehog_scan", "gitleaks_scan"],
    "smuggle": ["nuclei_scan"], "ssrf": ["nuclei_scan"], "ssti": ["nuclei_scan"],
    "swagger": ["dir_bruteforce"], "takeover": ["dnsx_resolve", "subfinder_enum"],
    "token": ["jwt_decode", "jwt_forge"], "upload": ["nuclei_scan"], "xssinject": ["xsstrike_scan", "dalfox_xss"],
    "xxe": ["nuclei_scan"], "rce": ["commix_scan", "nuclei_scan"],
}


_LOKAL = {"git_status", "git_log", "list_dir", "read_file", "write_file",
          "todo_write", "model_info", "ml_status", "next_tools", "tool_search",
          "wiring_status", "external_status", "python_exec", "python", "git_diff", "git_commit", "banner",
          "write_report", "save_evidence", "web_search", "selftest", "tools_catalog",
          "tool_call", "fix_wiring"}


_SERANG_P = re.compile(
    r"(sqlmap|dalfox|xsstrike|commix|xsrf|nuclei|msf|searchsploit|exploit|hydra|hashcat|"
    r"john_|ffuf|gobuster|dirsearch|ferox|trufflehog|gitleaks|brute|xor_|jwt_tool|jwt_forge|"
    r"takeover|subzy|smbmap|netexec|nxc|responder|crack)")
_PROBE_P = re.compile(
    r"(waf|whatweb|header|tls|httpx|subfinder|subjack|dnsx|naabu|nmap|masscan|katana|gau|"
    r"hakrawler|robots|banner|arp|tlsx|port_scan|jwt_decode|paramspider|arjun|wayback|"
    r"crawler|probe|wy_|traceroute|ping_sweep|sslyze|sslscan|testssl|enum4|fingerprint)")
_LABEL = {0: "recon", 1: "probe", 2: "serang"}


def _kelas(t: str) -> int:
    if _SERANG_P.search(t):
        return 2
    if _PROBE_P.search(t):
        return 1
    return 1


def _cocok(t: str, ctx: dict, tech: str, fase: int) -> bool:
    if _kelas(t) > max(fase, 1):
        return False
    if tech and t.startswith("wp_") and tech != "wordpress":
        return False
    if t in ("wy_evade", "wy_pathmut") and not ctx.get("waf"):
        return False
    if t in ("sqli_probe", "sqlmap_scan") and ctx.get("param_kind") == "none":
        return False
    if t in ("smbmap_list", "netexec_run", "enum4linux_ng"):
        p = str(ctx.get("port") or "")
        if p and not any(x in p for x in ("139", "445")):
            return False
    return True


def _ada(n: str) -> bool:
    return n in REGISTRY and n not in core.AUX


def _resolve(teknik: str) -> list[str]:
    n = (teknik or "").lower().strip()
    if not n:
        return []
    out = [t for t in REGISTRY if t == n]
    out += [t for t in _ALIAS.get(n, []) if t not in out]
    out += [t for t in REGISTRY if (t.startswith(n + "_") or t.endswith("_" + n)) and t not in out]
    out += [t for t in REGISTRY if n in t and t not in out]
    hasil, seen = [], set()
    for t in out:
        if t in seen or not _ada(t):
            continue
        seen.add(t)
        hasil.append(t)
    return hasil or ["nuclei_scan"]


def _borda(utama: list[str], kedua: list[str], bobot: float = 0.82) -> list[str]:
    skor: dict[str, float] = {}
    for i, t in enumerate(utama):
        skor[t] = skor.get(t, 0.0) + bobot * (len(utama) - i)
    for i, t in enumerate(kedua):
        skor[t] = skor.get(t, 0.0) + (1.0 - bobot) * (len(kedua) - i)
    return sorted(skor, key=lambda x: -skor[x])


def _urut(tech: str, n: int) -> list[str]:
    ctx = get_ctx()
    ctxd = dict(getattr(ctx, "ctx", None) or {})
    n_sudah = len(getattr(ctx, "_paksa", ()) or ())
    fase = 0 if n_sudah < 4 else 1 if n_sudah < 10 else 2
    b = bucket(tech)
    prior = core.rank_prior(b or tech or "generic", max(n * 4, n), ctx=ctxd or None)
    band = core.rank(b or tech or "generic", max(n * 4, n), ctx=ctxd or None)
    campur = _borda(prior, band) if band else prior
    hasil, sudah = [], set()
    for teknik in campur:
        for t in _resolve(teknik):
            if t in sudah or not _cocok(t, ctxd, tech, fase):
                continue
            sudah.add(t)
            hasil.append(t)
            if len(hasil) >= n:
                return hasil
    return hasil


@tool("next_tools", "Urutan tool berikutnya untuk target ini menurut bandit, sudah berupa nama tool nyata.",
      {"type": "object", "properties": {"tech": {"type": "string"}, "n": {"type": "integer"}}},
      category="meta")
async def next_tools(tech: str = "", n: int = 8, **_: object) -> str:
    ctx = get_ctx()
    tech = tech or getattr(ctx, "tech", "") or ""
    u = _urut(tech, n)
    return "URUTAN SERANG:\n" + "\n".join(
        f"{i + 1}. {t}  [{_LABEL[_kelas(t)]}]" for i, t in enumerate(u))


@tool("ml_status", "Status bandit: jumlah arm, bucket, tech/ctx terbaca, dan policy teratas.",
      {"type": "object", "properties": {}}, category="meta")
async def ml_status(**_ : object) -> str:
    ctx = get_ctx()
    tech = getattr(ctx, "tech", "") or ""
    core.init_db()
    c = core.db()
    try:
        n_arm = c.execute("SELECT COUNT(*) FROM arm").fetchone()[0]
        n_bk = c.execute("SELECT COUNT(DISTINCT bucket) FROM arm").fetchone()[0]
    finally:
        c.close()
    return (f"arm: {n_arm} | bucket: {n_bk} | tech: {tech or '-'} | ctx: {getattr(ctx, 'ctx', {})}\n"
            f"policy: {' > '.join(core.rank(tech or 'generic', 5, ctx=getattr(ctx, 'ctx', None)))}")


def _isi_arg(t: str) -> dict | None:
    from darkcode.agent import target as T

    spec = REGISTRY.get(t)
    if spec is None:
        return None
    skema = spec.schema or {}
    wajib = list(skema.get("required") or [])
    if not wajib:
        return {}
    props = skema.get("properties") or {}
    args: dict = {}
    for w in wajib:
        p = props.get(w) or {}
        if w == "port" or p.get("type") == "integer":
            args[w] = 443
        elif w in ("domain", "host", "hostname", "target_host"):
            args[w] = T.host() or T.current()
        else:
            args[w] = T.url_or()
        if not args[w]:
            return None
    return args


async def paksa(tech: str = "", sudah: set | None = None) -> tuple[str, dict] | None:
    """Tool teratas yang argumennya bisa diisi dari target, untuk jalan sendiri."""
    sudah = sudah or set()
    tech = tech or "recon"
    for t in _urut(tech, 40):
        if t in sudah or t in _LOKAL:
            continue
        args = _isi_arg(t)
        if args is None:
            continue
        return t, args
    return None



def urutan(tech: str, n: int = 10, ctx: dict | None = None) -> list[str]:
    """Bandit + ranker. Ranker hanya menyusun ulang hasil bandit, tidak menambah/mengurangi."""
    band = _urut(tech or "recon", n)
    if len(band) < 2:
        return band
    try:
        from darkcode.agent.kelas import KELAS, URUT_FASE
        from darkcode.ml import ranker
        from darkcode.ml.features import bucket as fbucket
        ctxd = ctx or {}
        b = fbucket(tech, ctxd)
        pasangan = []
        for t in band:
            fit = None
            for k, v in KELAS.items():
                if t == v.get("xp") or k in t:
                    b_kelas = fbucket(" ".join(v.get("tech") or ()), ctxd)
                    fit = {"af_tech": 1.0 if b and b in (v.get("tech") or ()) else 0.0,
                           "fase_dini": 1.0 / (1 + URUT_FASE.get(v["phase"], 9)),
                           "punya_verify": 1.0 if v.get("verify") else 0.0,
                           "jarak_kelas": 1.0 if b == b_kelas else 0.0,
                           "biaya": 0.0}
                    break
            if fit is None:
                return band
            pasangan.append((t, fit))
        return ranker.urut(pasangan)[:n]
    except Exception:
        return band


def urutan_teknik(tech: str, n: int = 5, ctx: dict | None = None) -> list[str]:
    """Sama seperti urutan tapi mengembalikan nama teknik (untuk evaluasi)."""
    from darkcode.ml import core
    ctx = ctx or {}
    band = core.rank_prior(tech or "recon", max(n * 4, n), ctx=ctx or None)
    if len(band) < 2:
        return band[:n]
    try:
        from darkcode.agent.kelas import KELAS, URUT_FASE
        from darkcode.ml import ranker
        from darkcode.ml.features import bucket as fbucket
        if not ranker.layak():
            return band[:n]
        b = fbucket(tech, ctx)
        pasangan = []
        for t in band:
            v = KELAS.get(t)
            if v is None:
                pasangan.append((t, {
                    "af_tech": 0.0, "fase_dini": 0.0, "punya_verify": 0.0,
                    "jarak_kelas": 0.0, "biaya": 0.0}))
                continue
            b_kelas = fbucket(" ".join(v.get("tech") or ()), ctx)
            pasangan.append((t, {
                "af_tech": 1.0 if b and b in (v.get("tech") or ()) else 0.0,
                "fase_dini": 1.0 / (1 + URUT_FASE.get(v["phase"], 9)),
                "punya_verify": 1.0 if v.get("verify") else 0.0,
                "jarak_kelas": 1.0 if b == b_kelas else 0.0,
                "biaya": 0.0}))
        return ranker.urut(pasangan)[:n]
    except Exception:
        return band[:n]
