"""Tangga langkah deterministik.

Harness tidak boleh memilih tool acak atau mengulang tool yang sudah dipakai.
Urutan ditentukan bentuk target + konteks hasil sebelumnya. Keluaran ML hanya
dipakai sebagai pelengkap di ekor tangga, bukan penentu utama.
Semua langkah dikembalikan sebagai run_command + perintah shell nyata supaya
tidak bergantung pada skema argumen tiap tool.
"""
from __future__ import annotations

import re
import shlex

from darkcode.agent.kelas import bucket, dari_teks

_LASTHOST = {"h": ""}
ROOT = ("http_fingerprint", "httpx", "whatweb")
WAF = ("wy_waf", "wy_evade", "wy_pathmut")
CRAWL = ("katana", "hakrawler")
PARAM = ("arjun", "paramspider", "x8")
TECH = {
    "php": ("sqlmap", "commix", "dirsearch"),
    "wordpress": ("wpscan", "dirsearch"),
    "asp": ("dirsearch", "ffuf"),
    "jsp": ("dirsearch", "ffuf"),
    "graphql": ("graphql_cop",),
}
IDOR = ("idor", "arjun")
_AWAL = {
    "idp": ("oauth", "jwtattack", "token", "redirect", "cors"),
    "spa": ("api", "graphql", "param", "secret"),
    "graphql": ("graphql", "api"),
    "storage": ("blob", "secret"),
    "wafed": ("waf", "cache", "hostheader", "smuggle"),
    "iis": ("method", "swagger"),
}
TAIL = ("nuclei_scan", "dalfox", "xsstrike", "nikto")


def _url(t: str) -> str:
    from urllib.parse import urlsplit
    import ipaddress

    t = (t or "").strip()
    if not t:
        return ""

    if any(ord(c) < 32 or c.isspace() for c in t):
        return ""

    if t.startswith("/") and _LASTHOST["h"]:
        return "https://" + _LASTHOST["h"] + t

    candidate = t if t.startswith(("http://", "https://")) else "https://" + t

    try:
        parsed = urlsplit(candidate)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return ""
        if parsed.username is not None or parsed.password is not None:
            return ""

        host = parsed.hostname
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if len(host) > 253:
                return ""
            labels = host.rstrip(".").split(".")
            if not all(
                label
                and len(label) <= 63
                and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", label)
                for label in labels
            ):
                return ""

        if parsed.port is not None and not (1 <= parsed.port <= 65535):
            return ""

        return candidate
    except (ValueError, TypeError):
        return ""


def _host(t: str) -> str:
    return re.sub(r"^https?://", "", _url(t)).split("/")[0]


_XP_SEEN = {"h": "", "s": set()}


def _xp_done(host: str) -> set:
    if _XP_SEEN["h"] != host:
        _XP_SEEN["h"] = host
        _XP_SEEN["s"] = set()
    return _XP_SEEN["s"]


def _cmd_xp(tek: str, target: str) -> str:
    url = _url(target)
    return ("cd ~/.wayangge && timeout 120 wy xp "
            + shlex.quote(tek) + " " + shlex.quote(url) + " 2>&1 | head -20")


def _cmd(tool: str, target: str) -> str:
    import shlex

    host = _host(target)
    if "." not in host and not _LASTHOST["h"]:
        return "echo 'BUKAN-HOST: target tanpa host'"
    if "." in host:
        _LASTHOST["h"] = host

    u = _url(target)
    if not u:
        return "echo 'TARGET-INVALID: URL kosong'"

    q = shlex.quote(u)
    qhost = shlex.quote(_host(target))

    table = {
        "http_fingerprint": (
            "P=/tmp/wy_p_$$.html; H=/tmp/wy_h_$$.txt; curl -sS -L -D $H -o $P --max-time 15 " + q
            + "; head -1 $H; grep -oiE '<title>[^<]*' $P | head -1; rm -f $P $H"
        ),
        "httpx": "curl -sS -o /dev/null -w '%{http_code} %{size_download} %{content_type}\\n' " + q,
        "whatweb": "whatweb --no-errors -a 1 " + q.rstrip("/") + " 2>/dev/null | head -5",
        "wy_waf": "wy waf " + q,
        "wy_evade": "wy evade " + q,
        "wy_pathmut": "wy pathmut " + q,
        "katana": "katana -u " + q + " -silent -jc -d 2 2>/dev/null | head -40",
        "hakrawler": "printf '%s\\n' " + q + " | hakrawler -depth 2 -plain 2>/dev/null | head -40",
        "arjun": "arjun -u " + q + " -m GET -t 4 --stable -q 2>/dev/null | head -20",
        "paramspider": "paramspider -d " + qhost + " 2>/dev/null | head -20",
        "sqlmap": "sqlmap -u " + q + " --batch --smart --level 2 --risk 1 2>/dev/null | tail -15",
        "commix": "commix -u " + q + " --batch 2>/dev/null | tail -10",
        "dirsearch": (
            "dirsearch -u " + q + " -t 20 --exclude-status 404 "
            "-e php,asp,aspx,jsp,html,js,txt,bak 2>/dev/null | head -25"
        ),
        "ffuf": (
            "ffuf -u " + shlex.quote(u.rstrip("/") + "/FUZZ")
            + " -w /usr/share/seclists/Discovery/Web-Content/"
            "raft-medium-files.txt -mc 200,204,301,302,401,403 -t 30 -s 2>/dev/null | head -25"
        ),
        "wpscan": "wpscan --url " + q + " --no-banner --random-user-agent 2>/dev/null | head -20",
        "graphql_cop": (
            "curl -sS -X POST -H 'Content-Type: application/json' "
            "-d '{\"query\":\"{__typename}\"}' " + q + " | head -c 400"
        ),
        "idor": "curl -sS -o /dev/null -w '%{http_code} %{size_download} %{url_effective}\\n' " + q,
        "nuclei_scan": (
            "nuclei -u " + q + " -silent -severity critical,high,medium -rl 30 "
            "2>/dev/null | head -20"
        ),
        "dalfox": "dalfox url " + q + " --silence --no-spinner 2>/dev/null | head -10",
        "xsstrike": "xsstrike -u " + q + " --crawl 2>/dev/null | tail -10",
        "nikto": "nikto -host " + q + " -nointeractive 2>/dev/null | head -15",
    }
    return table.get(
        tool,
        "curl -sS -o /dev/null -w '%{http_code} %{url_effective}\\n' " + q,
    )


def next_step(target: str, ctx: dict | None = None, sudah=(), ml_order=()) -> tuple[str, dict]:
    ctx = ctx or {}
    done = {s for s in (sudah or ()) if s}
    tech = (ctx.get("tech") or "").lower()
    order: list[str] = []
    if not ctx.get("resp"):
        order += ROOT
    if ctx.get("waf"):
        order += WAF
    for k, seq in TECH.items():
        if k in tech:
            order += seq
    order += CRAWL
    if "?" in (target or "") or ctx.get("endpoints"):
        order += PARAM
    order += IDOR + TAIL
    host = _host(target)
    done |= _xp_done(host)
    try:
        from darkcode.agent.kelas import kandidat as _kand
        _kelas = _kand(tech, done=done)
    except Exception:
        _kelas = []
    _b = bucket(tech)
    _dini = [k for k in _AWAL.get(_b, ()) if k not in done]
    _dini += [k for k in _kelas
              if k in ("waf", "swagger", "api", "graphql", "param", "fuzz", "method")
              and k not in _dini]
    _sisa = [k for k in _kelas if k not in _dini]
    _rantai: list[str] = []
    try:
        from darkcode.chain.plan import susun as _susun
        _punya = set(done)
        if ctx.get("tech"):
            _punya |= {t for t in str(ctx.get("tech")).split() if t}
        _punya |= {"fingerprint", "live", "host", "url"}
        for _s in _susun(_punya, bool(ctx.get("whitebox")), set(done)):
            _t = getattr(_s, "tek", None)
            _alat = (getattr(_t, "alat", ()) or ()) if _t else ()
            for _nm in (_alat or ((getattr(_t, "nama", ""),) if _t else ())):
                if _nm and _nm not in done and _nm not in _rantai:
                    _rantai.append(_nm)
    except Exception:
        pass
    _minta = [k for k in dari_teks(str(ctx.get("task") or "")) if k not in done]
    _awal = list(ROOT) + (list(WAF) if ctx.get("waf") else []) + list(CRAWL)
    _kepala = ["xp:" + k for k in _minta] + _awal + [t for t in (ml_order or ()) if t not in done]
    try:
        from darkcode.ml.calib import p as _calp
        _k = lambda x: (_calp(x.split(":")[-1]) or 0.0)  # noqa: E731
        _rantai.sort(key=_k, reverse=True)
        _dini.sort(key=_k, reverse=True)
        _sisa.sort(key=_k, reverse=True)
    except Exception:
        pass
    order = (_kepala
             + _rantai
             + ["xp:" + k for k in _dini]
             + [t for t in order if t not in set(_kepala)]
             + ["xp:" + k for k in _sisa])
    for tool in order:
        if not tool or tool in done:
            continue
        if tool.startswith("xp:"):
            _xp_done(host).add(tool[3:])
            return tool[3:], {"command": _cmd_xp(tool[3:], target)}
        return tool, {"command": _cmd(tool, target)}
    url = _url(target)
    if not url:
        return "run_command", {"command": "echo 'TARGET-INVALID: URL kosong'"}
    return "run_command", {
        "command": "curl -sS -L --max-time 15 " + shlex.quote(url) + " | head -c 800"
    }


def used(history) -> set:
    result = set()
    for message in history or []:
        name = getattr(message, "name", "")
        if name:
            result.add(name)

        for call in getattr(message, "tool_calls", None) or []:
            call_name = getattr(call, "name", "")
            if call_name:
                result.add(call_name)

    return result
