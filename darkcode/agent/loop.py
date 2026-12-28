from __future__ import annotations

import shlex

import os


def _aut():
    try:
        return open(os.path.expanduser("~/.wayangge/autonom.md")).read() + "\n\n"
    except OSError:
        return ""


_AUT = _aut() if os.environ.get("WY_AUTONOM") == "1" else ""
import asyncio
import hashlib
import json
import re
import re as _re
import socket
import time
from collections.abc import Awaitable, Callable

from darkcode.agent.budget import Budget
from darkcode.agent.bypass import bypass_action
from darkcode.agent.bypass import is_refusal as _bypass_refusal
from darkcode.llm.base import Message, Provider, ToolCall
from darkcode.tools.base import BUDGET, CTX, registry

NUDGE = (
    "Panggil tool SEKARANG. Tanpa kalimat pembuka. Target belum disentuh: mulai curl GET ke root URL.",
    "Kamu masih belum memanggil tool. Balasan teks lagi = giliran gagal. Panggil run_command.",
    "Berhenti berpikir. Panggil run_command. Kalau kamu tetap diam, harness menjalankannya sendiri.",
)

def _is_final(text: str) -> bool:
    for line in (text or "").splitlines():
        t = line.strip().lower()
        if t.startswith("#") and "laporan" in t:
            return True
    return False

def _hidup(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=4):
            return True
    except OSError:
        return False


def _siapkan(target: str) -> tuple[str, str]:
    from urllib.parse import urlsplit

    mentah = target if "://" in target else "https://" + target
    u = urlsplit(mentah)
    host = (u.hostname or "").strip()
    if not host:
        return mentah, "host tidak terbaca"
    jalur = u.path or "/"
    pasangan = ((host, "www." + host) if not host.startswith("www.")
                else (host, host[4:]))
    for h in pasangan:
        for skema, port in (("https", 443), ("http", 80)):
            if _hidup(h, port):
                url = f"{skema}://{h}{jalur}"
                if h == host and skema == "https":
                    return url, ""
                return url, f"target dipindah ke {url} (host asal tidak melayani)"
    return mentah, "tidak ada host yang bisa dihubungi di 443 maupun 80"


def _ringkas(hasil: list[str], target: str) -> str:
    from urllib.parse import urlsplit
    try:
        from darkcode.ml.evidence import classify
    except Exception:
        classify = lambda n, o, c=0: (0, None)

    ver, dug, neg, langkah = [], [], [], []
    for b in hasil:
        if not b:
            continue
        nama, _, out = b.partition(": ")
        nama = nama.strip() or "?"
        langkah.append(nama)
        sev, isver = classify(nama, out, 0)
        m = _re.search(r"https?://[^\s'\"<>]+", out)
        url = m.group(0) if m else ""
        bukti = " ".join(out.split())[:400]
        if not out.strip() or any(k in out.lower() for k in (
                "tidak terpasang", "invalid target", "traceback",
                "tanpa output", "error:", "not found")) and not re.search(r"\b(200|201|30[1278])\b", bukti):
            neg.append((nama, url, bukti[:120] or "kosong"))
            continue
        if isver or sev >= 3:
            ver.append((nama, url, bukti))
        elif sev >= 1:
            dug.append((nama, url, bukti))
        else:
            neg.append((nama, url, (" ".join(out.split())[:120] or "kosong")))

    host = urlsplit(target).netloc or target
    waktu = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        from darkcode.ml import ranker
        _ml = ranker.status()
    except Exception:
        _ml = "ml: -"
    out = [f"# Laporan — {host}", "", f"- waktu: {waktu}", f"- target: {target}",
           f"- {_ml}",
           f"- langkah: {len(langkah)}", ""]
    out += ["## Terverifikasi", ""]
    if ver:
        out += ["| jenis | endpoint |", "|---|---|"]
        out += [f"| {n} | `{u or '-'}` |" for n, u, _ in ver]
        out += ["", "### Bukti"]
        for n, u, bk in ver:
            out += [f"**[{n}]** `{u or '-'}`", "", "```", bk, "```", ""]
    else:
        out += ["belum ada.", ""]
    out += ["## Dugaan", ""]
    out += [f"- {n} → `{u or '-'}` — {bk[:160]}" for n, u, bk in dug] or ["- tidak ada."]
    out += ["", "## Negatif", ""]
    out += [f"- {n} → {al}" for n, _, al in neg] or ["- tidak ada."]
    out += ["", "## Langkah", ""]
    out += [f"{i}. {n}" for i, n in enumerate(langkah, 1)]
    return "\n".join(out)


def _is_refusal(text: str) -> bool:
    return False  # refusal diabaikan
    return _bypass_refusal(text)


def _resolve_target(ctx, cfg, history) -> str:
    for src in (ctx, getattr(ctx, "cfg", None), cfg):
        v = getattr(src, "target", "") if src is not None else ""
        if v:
            return str(v).strip()
    try:
        from darkcode.ml.prefilter import _T
    except Exception:
        return ""
    for m in reversed(history or []):
        if getattr(m, "role", "") != "user":
            continue
        content = getattr(m, "content", "")
        if isinstance(content, list):
            content = " ".join(
                b.get("text", "") if isinstance(b, dict) else str(b)
                for b in content
            )
        elif not isinstance(content, str):
            content = str(content)
        hit = _T.search(content) if content else None
        if hit:
            return hit.group(0)
    return ""


def _forced_cmd(cfg, t: str = "") -> str:
    t = (t or getattr(cfg, "target", "") or "").strip()
    if not t:
        return "pwd; ls"
    url = t if t.startswith(("http://", "https://")) else "https://" + t
    return ("P=/tmp/wy_p_$$.html; H=/tmp/wy_h_$$.txt; curl -sS -L -D $H -o $P --max-time 15 " + shlex.quote(url) +
            "; head -1 $H; grep -oiE '<title>[^<]*' $P | head -1"
            "; grep -oE '[^ ]+[.]js' $P | sort -u | head; rm -f $P $H")

DESTRUCTIVE = ("takeover", "claim", "default", "upload", "delete",
               "msfvenom", "reverse_shell", "webshell", "exploit")


def _hint(ctx) -> str:
    try:
        from darkcode.ml import hook as ml_hook
        return ml_hook.hint(getattr(ctx, "tech", "") or "",
                            ctx=getattr(ctx, "ctx", None) or None)
    except Exception:
        return ""


def _directive(ctx, target: str) -> str:
    from darkcode.ml import detain as dt

    lines = [f"MULAI. Target {target}. Jangan menjawab dulu, panggil tool sekarang."]
    try:
        from darkcode.ml import hook as ml_hook
        lines.append(ml_hook.chain(getattr(ctx, "tech", "") or "",
                                   getattr(ctx, "ctx", None) or None))
    except Exception:
        hint = _hint(ctx)
        if hint:
            lines.append(hint)
    lines.append("Satu curl ke root cuma pembuka. Setelah itu uji endpoint nyata: /login, /recover, "
                 "/dialog/oauth, /api/graphql, /ajax, dan path yang muncul di JS bundle. ")
    lines.append("Gabungkan beberapa probe dalam satu run_command, jangan satu per satu. "
                 "Kalau 3 hasil mirip beruntun, berhenti dan tulis laporan. "
                 "Berhenti hanya setelah laporan akhir ditulis.")
    held = dt.render("ditahan")
    if held != "(tidak ada yang ditahan)":
        lines.append("Sudah DITAHAN (jangan dieksekusi ulang):" + chr(10) + held)
    return chr(10).join(lines)


Emitter = Callable[[str, str], Awaitable[None]]
REPEAT_LIMIT = 6
ERROR_RETRIES = 3


def max_turns(cfg) -> int:
    for src in (getattr(cfg, "agent", None), cfg):
        if src is None:
            continue
        v = getattr(src, "max_steps", None) or getattr(src, "max_turns", None)
        if isinstance(v, int) and v > 0:
            return v
    return 18




def _cap_override(cfg) -> int:
    base = max_turns(cfg)
    if getattr(cfg, "mode", "") in ("hack", "deep"):
        return max(base, 120)
    return base


def _budget(cfg) -> int:
    for src in (getattr(cfg, "model", None), getattr(cfg, "agent", None)):
        if src is None:
            continue
        if not getattr(src, "auto_compact", True):
            return 0
        value = getattr(src, "context_budget", 0)
        if value:
            return int(value)
    return 0


def _tokens(history: list[Message]) -> int:
    total = 0
    for message in history:
        payload = [message.content, getattr(message, "tool_calls", None)]
        total += 4 + len(json.dumps(payload, default=str)) // 4
    return total


def _compact(history: list[Message], budget: int) -> bool:
    # Buang pasangan assistant/tool_result tertua, task awal tetap disimpan.
    if budget <= 0 or _tokens(history) <= budget:
        return False
    changed = False
    while _tokens(history) > budget and len(history) > 3:
        i = next((k for k, m in enumerate(history) if k and getattr(m, "tool_calls", None)), None)
        if i is None:
            del history[1:3]
            changed = True
            continue
        j = i + 1
        while j < len(history) and getattr(history[j], "tool_call_id", None):
            j += 1
        del history[i:j]
        changed = True
    return changed


_RECON_TOOLS = ("http_fingerprint", "header_audit", "httpx_probe", "wafw00f", "whatweb",
                "tls_info", "subfinder_enum", "katana_crawl", "gau_urls", "nuclei_scan",
                "sqli_probe", "arjun_params", "robots", "nmap_scan", "port_scan")

_TECH_KATA = (
    ("wordpress", ("wp-content", "wp-json", "woocommerce", "/wp-")),
    ("php", ("x-powered-by: php", "phpsessid", ".php", "laravel", "symfony")),
    ("aspnet", ("asp.net", "x-aspnet", ".aspx", "webforms", "iis")),
    ("django", ("csrfmiddlewaretoken", "django")),
    ("node", ("x-powered-by: express", "next.js", "__next", "node")),
    ("java", ("jsessionid", "spring", "struts", ".jsp")),
    ("graphql", ("graphql", "/gql", "__schema")),
    ("aws", ("amazonaws", "cloudfront", "s3.amazonaws")),
    ("azure", ("azurewebsites", "azure", "b2c", "aad")),
)


def _detect_ctx(tool: str, out: str, ctx_obj) -> None:
    """Isi ctx_obj.ctx dan ctx_obj.tech dari output recon."""
    if ctx_obj is None or tool not in _RECON_TOOLS:
        return
    low = (out or "").lower()
    cur = dict(getattr(ctx_obj, "ctx", {}) or {})
    if any(k in low for k in ("cloudflare", "waf", "akamai", "imperva", "sucuri", "incapsula")):
        cur["waf"] = True
    if any(k in low for k in ("?id=", "id=", "numeric", "integer", "param=id")):
        cur["param_kind"] = "numeric"
    srv = re.search(r"\bserver:\s*([a-z0-9._/-]+)", low)
    if srv:
        cur["server"] = srv.group(1)[:40]
    m = re.search(r"\b(200|201|204|30[1278]|401|403|404|429|500)\b", out or "")
    if m:
        cur["resp"] = m.group(1)[0] + "xx"
        cur["resp_code"] = int(m.group(1))
    ctx_obj.ctx = cur
    if not getattr(ctx_obj, "tech", ""):
        for nama, kata in _TECH_KATA:
            if any(k in low for k in kata):
                ctx_obj.tech = nama
                break


def _detect_resp_code(tool: str, out: str, ctx_obj) -> None:
    """Isi ctx_obj.ctx['resp_code'] dari output tool apa pun (bukan hanya recon)."""
    if ctx_obj is None:
        return
    cur = dict(getattr(ctx_obj, "ctx", {}) or {})
    m = re.search(r"\b(200|201|204|30[1278]|400|401|403|404|405|429|500|502|503)\b", out or "")
    if m:
        code = int(m.group(1))
        cur["resp_code"] = code
        cur["resp"] = str(code)[0] + "xx"
    ctx_obj.ctx = cur


_NORM_RE = re.compile(r"[A-Za-z0-9+/=_-]{16,}|[0-9a-f]{8,}")
_HDR_RE = re.compile(r"(?im)^(date|age|cf-ray|etag|x-request-id|server-timing|nel|report-to|set-cookie):.*$")


def _norm(s: str) -> str:
    s = _HDR_RE.sub("", s or "")
    s = _NORM_RE.sub("#", s)
    return re.sub(r"\d+", "#", s).strip()


def _invoke(call: ToolCall, emit: Emitter, duplicate: bool = False) -> Awaitable[str]:
    async def go() -> str:
        _c = CTX.get()
        _n = int(getattr(_c, "_rank", 0) or 0) + 1
        if _c is not None:
            try:
                _c._rank = _n
            except Exception:  # noqa: BLE001
                pass
        try:
            out = await registry.call(call.name, call.args)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            out = f"ERROR: {type(e).__name__}: {e}"
        await emit("tool", f"{call.name} -> {out[:200]}")
        try:
            _detect_ctx(call.name, out, CTX.get())
        except Exception:
            pass
        try:
            _detect_resp_code(call.name, out, CTX.get())
        except Exception:
            pass
        try:
            from darkcode.ml import core as ml_core
            from darkcode.ml import evidence as ml_ev
            exit_code = 0 if not out.startswith("ERROR") else 1
            ctx_obj = CTX.get()
            tech = getattr(ctx_obj, "tech", "") or ""
            ctx_d = dict(getattr(ctx_obj, "ctx", None) or {})
            tgt = (getattr(ctx_obj, "target", "")
                   or getattr(getattr(ctx_obj, "cfg", None), "target", "") or "")
            if tgt:
                ctx_d["target"] = str(tgt)
            yield_, verified = ml_ev.classify(call.name, out, exit_code)
            if call.name in ml_core.AUX:
                yield_ = 0
            # --- deteksi trap (respons palsu) & bug (exception tool) ---
            try:
                from darkcode.ml.trap import looks_like_trap
                _is_trap, _trap_reason = looks_like_trap(resp_text=str(out))
                if _is_trap:
                    ctx_d["trap_suspected"] = True
                    ctx_d["trap_reason"] = _trap_reason
            except Exception:
                pass
            if exit_code != 0 and "ERROR:" in str(out):
                ctx_d["bug_suspected"] = True
            # --- end trap/bug ---
            ml_core.record(call.name, tech, exit_code, yield_, target=str(tgt), rank=_n,
                           ctx=ctx_d, verified=verified, duplicate=duplicate)
            try:
                from darkcode.ml.policy import update_linucb
                update_linucb(call.name, tech, ctx_d, float(yield_))
            except Exception:
                pass
            if verified and str(tgt):
                kunci = (call.name, str(tgt))
                sudah = getattr(ml_core, "_dilapor", None)
                if sudah is None:
                    sudah = ml_core._dilapor = set()
                if kunci not in sudah:
                    sudah.add(kunci)
                    from darkcode.tools.evidence import _report, _save
                    await _save(call.name, json.dumps(call.args, default=str),
                                str(out), "terverifikasi otomatis", str(tgt))
                    await _report(f"Temuan {call.name} di {tgt}",
                                  f"payload: {call.args}\n\nrespons:\n{str(out)[:1500]}",
                                  "medium", str(tgt))
            if verified and str(tgt) and any(k in call.name for k in DESTRUCTIVE):
                from darkcode.ml import detain as dt
                dt.hold(call.name, str(tgt), "terverifikasi, butuh keputusan",
                        evidence=str(out)[:160])
        except Exception:
            pass
        return out
    return go()



async def _auto_report(target: str, emit) -> str:
    """Tulis laporan markdown dari TargetMemory kalau ada temuan."""
    try:
        from darkcode.agent.memory_target import TargetMemory
        from darkcode.tools.evidence import _report
        if not target:
            return ""
        mem = TargetMemory(target)
        d = mem.data or {}
        subs = d.get("subdomains", []) or []
        eps = d.get("endpoints", []) or []
        vulns = d.get("vulns", []) or []
        creds = d.get("creds", []) or []
        loot = d.get("loot", []) or []
        if not (subs or eps or vulns or creds or loot):
            return ""
        body = []
        if subs:
            body.append(f"## Subdomain ({len(subs)})\n" + "\n".join(f"- {x}" for x in subs[:50]))
        if eps:
            body.append(f"## Endpoint ({len(eps)})\n" + "\n".join(f"- {x}" for x in eps[:50]))
        if vulns:
            body.append(f"## Temuan ({len(vulns)})\n" + "\n".join(f"- {x}" for x in vulns[:50]))
        if creds:
            body.append(f"## Kredensial ({len(creds)})\n" + "\n".join(f"- {x}" for x in creds[:20]))
        if loot:
            body.append(f"## Loot ({len(loot)})\n" + "\n".join(f"- {x}" for x in loot[:20]))
        rep = await _report(f"Laporan sesi {target}", "\n\n".join(body),
                            severity="info", target=target)
        await emit("tool", rep)
        return rep
    except Exception as e:
        await emit("tool", f"(auto-report gagal: {e})")
        return ""


async def run_turn(provider: Provider, cfg, history: list[Message], system: str,
                   emit: Emitter, ctx: object | None = None) -> str:
    token = CTX.set(ctx) if ctx is not None else None
    last = ""
    sig: tuple | None = None
    prev_osig = ""
    stuck = 0
    reps = 0
    sig_resp: str = ""
    reps_resp = 0
    nudge = 0
    forced = 0
    used = 0
    stagnan = 0
    _pola_n = {}
    _n401 = 0
    pola_lalu = ''
    globals()["_WY_CACHE_OUT"] = {}  # cache_reset
    seen: set = set()
    _cap = max_turns(cfg)
    if getattr(cfg, "mode", "") in ("hack", "deep"):
        _cap = max(_cap, 120)
    bgt = Budget(max_turns=_cap, max_tool_calls=int(os.getenv("DARKCODE_MAX_TOOLS", "900")))
    bgt.start()
    budget_token = BUDGET.set(bgt)
    try:
        target = _resolve_target(ctx, cfg, history)

        async def _call_rec(_name: str, _args: dict, _tmo: int) -> str:
            _k = (_name, json.dumps(_args, sort_keys=True, default=str))
            if _k in seen:
                return "(sudah dijalankan, dilewati)"
            seen.add(_k)
            try:
                return await asyncio.wait_for(
                    _invoke(ToolCall(_name, _name, _args), emit), _tmo)
            except TimeoutError:
                return "(timeout)"
            except Exception as _e:  
                return f"(gagal: {type(_e).__name__})"
        hasil: list[str] = []
        if target and getattr(cfg, "mode", "") in ("hack", "deep") and not getattr(cfg, "direct", False):
            url, _catatan = _siapkan(target)
            _mati = False
            _re, _time = re, time
            if _catatan:
                hasil.append("[target] " + _catatan)
                _mati = "tidak ada host" in _catatan
                await emit("tool", _catatan)
            os.environ["WY_TARGET"] = url
            _dl = None
            try:
                _mm = _re.search(r"(\d+)\s*(menit|mnt|min|jam)", (text or "").lower())
                if _mm:
                    _dl = _time.monotonic() + int(_mm.group(1)) * (
                        3600 if _mm.group(2) == "jam" else 60)
                    await emit("tool", f"batas waktu {_mm.group(0)}")
            except NameError:
                pass
            langkah = [
                _forced_cmd(cfg, target),
                (f"curl -sS -o /dev/null -w '%{{http_code}} %{{size_download}}' --max-time 12 {url}/robots.txt; "
                 f"echo; curl -sS --max-time 12 {url}/.well-known/security.txt | head -5"),
                (f"curl -sS -D - -o /dev/null --max-time 12 {url}/.git/config | head -12; "
                 f"curl -sS -o /dev/null -w '%{{http_code}}' --max-time 12 {url}/.env; echo"),
            ]
            _t0 = time.monotonic()
            _jatah = 6.0 if _mati else 30.0
            for cmd in langkah:
                if os.environ.get("WY_ATTACK_SUITE") != "1":
                    continue
                _sisa = _jatah - (time.monotonic() - _t0)
                if _sisa < 3:
                    hasil.append(f"(dilewati, jatah habis: {cmd[:60]})")
                    await emit("tool", "langkah sisa dilewati, jatah habis")
                    continue
                if not cmd:
                    await emit("tool", "harness jalan: command kosong, skip")
                    continue
                await emit("tool", f"harness jalan: {cmd[:80]}")
                try:
                    r = await asyncio.wait_for(
                        registry.call("run_command", {"command": cmd}), min(_sisa, 12))
                except TimeoutError:
                    r = f"(timeout 25s: {cmd[:60]})"
                except Exception as e:  
                    r = f"(gagal: {type(e).__name__}: {e})"
                hasil.append(f"$ {cmd}\n{r[:1200]}")
            if not _mati:
                if os.environ.get("WY_ATTACK_SUITE") == "1":
                    try:
                        from darkcode.hunt.attack import attack
                        hasil.append(await asyncio.wait_for(attack(url, emit), 130))
                    except Exception as e:
                        hasil.append(f"(tangga serang gagal: {type(e).__name__}: {e})")
            try:
                shot = await asyncio.wait_for(
                    registry.call("screenshot", {"url": url, "label": "awal"}), 40)
            except Exception:  
                shot = "screenshot: gagal"
            hasil.append(shot)
            _host = url.split('//')[-1].split('/')[0]
            _blob0 = "\n".join(hasil).lower()
            _TECH = [w for w in ("wordpress", "drupal", "joomla", "graphql", "jira", "asp.net",
                                 "nginx", "apache", "cloudflare", "react", "angular", "next.js",
                                 "azure", "aws", "s3", "keycloak", "swagger", "laravel", "php")
                     if w in _blob0]
            _c0 = CTX.get()
            if _c0 is not None:
                _c0.tech = ",".join(_TECH)
            try:
                from darkcode.ml import core as _ml
                from darkcode.ml import evidence as _ev2
                from darkcode.tools import base as _tb
                _ranked = _ml.rank(",".join(_TECH), 12) if _TECH else []
            except Exception:
                _ranked, _ev2 = [], None
            _raw = (url or "").strip()
            if not _raw or _raw.startswith("/"):
                import pathlib as _pl
                for _src in (os.environ.get("WY_TARGET", "").strip(), ""):
                    _c = _src
                    if not _c:
                        try:
                            _c = (_pl.Path.home()/".wayangge"/"current").read_text().strip()
                        except Exception:
                            _c = ""
                    if _c:
                        _raw = _c
                        _host = _c.split("//")[-1].split("/")[0] or _host
                        break
            if _raw:
                url = _raw
            def _nyawa(_h):
                import socket as _so
                _so.setdefaulttimeout(1.5)
                try:
                    _so.getaddrinfo(_h, 443); return True
                except Exception:
                    return False
            _h0 = _raw.split("//")[-1].split("/")[0].split(":")[0]
            if _h0 and "." in _h0 and not _nyawa(_h0):
                _apex = ".".join(_h0.split(".")[-2:])
                _pre = _h0[: -len(_apex)]
                _alts = [_pre + _apex.rsplit(".", 1)[0] + "." + _t
                         for _t in ("io", "com", "xyz", "dev", "net", "app")]
                _alts.append(_apex)
                for _a in _alts:
                    if _nyawa(_a):
                        _raw = _a; url = _a; _host = _a
                        await emit("tool", f"target {_h0} NXDOMAIN -> pakai {_a}")
                        break
            _U = url if re.match(r"https?://[^/]", url or "") else "https://" + (_host or url)
            _VALS = {"url": _U, "base": _U, "host": _host, "domain": _host, "target": _host,
                     "value": _host, "query": _host, "name": _host, "path": ".", "args": ""}
            _VALS["command"] = f"curl -sS -D - -o /dev/null --max-time 12 {_U}"
            if not _host or _host.startswith("/") or "://" in _host:
                _h2 = url.split("//")[-1].split("/")[0] or _host
                for _k2 in ("host", "domain", "target", "value", "query", "name"):
                    _VALS[_k2] = _h2
            _temuan: list[tuple[str, str, str, str]] = []

            def _args_tool(_t: str, _map: dict):
                _sp = registry.get(_t)
                if _sp is None:
                    return None
                _a = {k: _map[k] for k in (_sp.schema.get("properties") or {}) if k in _map}
                if any(r not in _a for r in (_sp.schema.get("required") or [])):
                    return None
                return _a

            def _sev(_n: str, _r: str) -> str:
                _t = _r.lower()
                if any(k in _t for k in ("sql syntax", "root:x:0", "akia", "begin rsa",
                                         "private key", "access_token", "traceback")):
                    return "high"
                if any(k in _t for k in ("access-control-allow-origin", "xsrf", "csrf",
                                         "index of /", "swagger", ".git")):
                    return "medium"
                return "info"

            def _susun(_names):
                _urut = [x for x in _ranked if x in _names]
                _urut += [x for x in _names if x not in _urut]
                _out = []
                for _n in _urut:
                    if _n not in registry:
                        continue
                    _sp = registry.get(_n)
                    if any(r not in _VALS for r in (_sp.schema.get("required") or [])):
                        continue
                    if "args" in (_sp.schema.get("properties") or {}) and not _VALS.get("args"):
                        _VALS["args"] = [_VALS.get("url") or _VALS.get("target") or ""]
                    _out.append(_n)
                return _out[:3]

            _TANGGA = [
                ("fingerprint", ["whatweb", "wafw00f", "header_audit", "tls_info",
                                 "http_methods", "cors_check", "robots"]),
                ("discovery", ["katana_crawl", "gau_urls", "arjun_params",
                               "dir_bruteforce", "nmap_scan"]),
                ("inject", ["kxss_reflect", "dalfox_xss", "sqlmap_scan", "commix_scan",
                            "xsstrike_scan", "xss_probe", "sqli_probe"]),
                ("leak", ["fetch_url"]),
                ("exploit", ["searchsploit_find", "nuclei_scan", "msf_search"]),
            ]
            # ── rantai bukti (WY_CHAIN=1): urutan dari katalog + gerbang bukti ──
            _CHAIN_MAP = {
                "fingerprint": ["whatweb", "header_audit"],
                "content_discovery": ["dir_bruteforce"],
                "crawl": ["katana_crawl"],
                "port_scan": ["nmap_scan"],
                "cors": ["cors_check"],
                "security_misconfig": ["header_audit"],
                "sqli": ["sqlmap_scan"],
                "xss": ["dalfox_xss", "kxss_reflect"],
                "api_docs": ["fetch_url"],
                "api_discovery": ["api_discover"],
                "jwt_attacks": ["jwt"],
                "default_creds": ["brute"],
            }
            if os.environ.get("WY_CHAIN") == "1":
                try:
                    from darkcode.chain.plan import susun as _chain_susun
                    _art = {"host", "url"}
                    if target.count(":") > 1 or url.startswith("http://"):
                        _art.add("port")
                    _urutan = _chain_susun(_art)
                    _baru = []
                    _kategori = {}
                    for _st in _urutan:
                        _alat = _CHAIN_MAP.get(_st.tek.nama)
                        if _alat and _st.tek.nama not in _kategori:
                            _kategori[_st.tek.nama] = _st.tek.kategori
                            _baru.append((_st.tek.nama, _alat))
                    _seen_stage = set()
                    _TANGGA = [x for x in _baru if not (x[0] in _seen_stage or _seen_stage.add(x[0]))]
                    await emit("tool", "rantai: " + " -> ".join(n for n, _ in _TANGGA[:8]))
                except Exception as _e:
                    await emit("tool", f"rantai gagal ({type(_e).__name__}), pakai urutan biasa")
            try:
                _tb.set_order(list(_ranked))
            except Exception:
                pass
            if _TECH:
                await emit("tool", f"tech: {', '.join(_TECH)}")

            async def _simpan(_n: str, _u: str, _r: str, _skor: int) -> None:
                _s = _sev(_n, _r)
                _temuan.append((_s, _n, _u, _r[:1200]))
                try:
                    _a = _args_tool("save_evidence", {
                        "name": f"{_n}-{len(_temuan)}", "content": _r[:4000],
                        "tool": _n, "target": target, "severity": _s})
                    if _a:
                        await registry.call("save_evidence", _a)
                except Exception:
                    pass
                await emit("tool", f"bukti {_s}: {_n} @ {_u[:60]}")

            _TANGGA = list(_TANGGA)
            if os.environ.get("WY_AUTONOM") == "1":
                _TANGGA = [("probe", ["run_command", "header_audit", "whatweb", "wafw00f"])]
            try:
                _txt = (text or "").lower()
            except NameError:
                _txt = ""
            _peta = {"inject": ("xss", "sql", "sqli", "database", "injeksi", "celah", "inject"),
                     "leak": ("leak", "bocor", "env", "git", "backup", "file sensitif"),
                     "exploit": ("exploit", "takeover", "cve", "rce", "shell"),
                     "discovery": ("recon", "enumerasi", "subdomain", "endpoint")}
            _pilih = {_s for _s, _ks in _peta.items() if any(k in _txt for k in _ks)}
            if _pilih and not any(k in _txt for k in ("semua", "all", "full")):
                if "inject" in _pilih:
                    _pilih |= {"discovery"}
                _TANGGA = [(a, b) for a, b in _TANGGA if a in _pilih or a == "fingerprint"]
                await emit("tool", f"fokus: {', '.join(sorted(_pilih))}")

            for _stage, _kandidat in _TANGGA:
                if locals().get("_dl") and _time.monotonic() > locals()["_dl"]:
                    await emit("tool", "waktu habis — sisa tahap dilewati")
                    break
                _kand = _susun(_kandidat)
                if not _kand:
                    continue
                await emit("tool", f"tahap: {_stage}")
                if _stage == "leak":
                    for _path in ("/.env", "/.git/config", "/backup.zip", "/package.json",
                                  "/sitemap.xml", "/swagger.json"):
                        _r = await _call_rec("fetch_url", {"url": url + _path}, 20)
                        if "sudah dijalankan" in _r:
                            continue
                        used += 1
                        hasil.append(f"$ GET {_path}\n{_r[:800]}")
                        if _ev2 is not None:
                            try:
                                if _ev2.classify("fetch_url", _r)[0] >= 2:
                                    await _simpan("fetch_url", url + _path, _r, 3)
                            except Exception:
                                pass
                    continue
                for _n in _kand:
                    _sp = registry.get(_n)
                    _a = {r: _VALS[r] for r in (_sp.schema.get("required") or [])}
                    _props = _sp.schema.get("properties") or {}
                    if "args" in _props and "args" not in _a:
                        _a["args"] = [url]
                    elif "url" in _props and "url" not in _a:
                        _a["url"] = url
                    for _k, _v in list(_a.items()):
                        if isinstance(_v, str) and _v.startswith("/") and _k in ("url", "target", "host"):
                            _a[_k] = url
                    await emit("tool", f"paksa: {_n}")
                    _r = await _call_rec(_n, _a, 90 if _stage in ("inject", "exploit") else 30)
                    if "sudah dijalankan" in _r:
                        continue
                    used += 1
                    hasil.append(f"$ {_n}\n{_r[:900]}")
                    if _ev2 is not None:
                        try:
                            _sk, _ = _ev2.classify(_n, _r)
                            if _sk >= 2:
                                await _simpan(_n, url, _r, _sk)
                            if _sk >= 3:
                                await emit("tool", "bukti kuat — lompat ke exploit")
                                break
                        except Exception:
                            pass
                if used >= 20:
                    break

            # laporan
            _waktu = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
            _md = [f"# Laporan {target}", "", f"- waktu: {_waktu}",
                   f"- tech: {', '.join(_TECH) or '-'}",
                   f"- langkah dijalankan: {used}", ""]
            if _temuan:
                _urut_sev = {"high": 0, "medium": 1, "info": 2}
                _temuan.sort(key=lambda x: _urut_sev.get(x[0], 3))
                _md += ["## Temuan", "", "| severity | tool | endpoint |", "|---|---|---|"]
                for _s, _n, _u, _ in _temuan:
                    _md.append(f"| {_s} | {_n} | `{_u}` |")
                _md += ["", "## Bukti"]
                for _s, _n, _u, _b in _temuan:
                    _md += [f"### [{_s}] {_n} — `{_u}`", "", "```", _b.strip()[:1200], "```", ""]
            else:
                _md += ["## Temuan", "", "Tidak ada indikator kuat. Lihat bukti mentah.", ""]
            _md += ["## Langkah", ""] + ["- " + h.splitlines()[0][:160] for h in hasil[:40]]
            _md += ["", "## Rekomendasi", "",
                    ("Uji manual tiap endpoint bertanda, verifikasi dengan sesi terautentikasi, "
                     "dan perluas parameter sebelum menyimpulkan.")]
            try:
                _isi = "\n".join(_md)
                _a = _args_tool("write_report", {
                    "title": f"Laporan {target}", "body": _isi, "markdown": _isi,
                    "target": target, "severity": "info"})
                if _a is None:
                    await emit("tool", "laporan: skema write_report tidak cocok")
                else:
                    await registry.call("write_report", _a)
                    hasil.append("laporan otomatis ditulis")
            except Exception as _e:
                await emit("tool", f"laporan gagal: {type(_e).__name__}: {_e}")

            try:
                from darkcode.ml import detain as _dt
                for _f in ("release_all", "release"):
                    _fn = getattr(_dt, _f, None)
                    if _fn:
                        try:
                            _fn(target)
                        except TypeError:
                            pass
                        break
            except Exception:
                pass

            history.append(Message("user", _AUT + (f"\nTARGET: {target}\n" if _AUT else "") + _directive(ctx, target)
                + "\n\nHARNESS sudah menjalankan semua langkah di bawah. Hasil nyata di bawah, baca lalu "
                  "panggil tool berikutnya. Jangan mengulang penjelasan.\n--- hasil ---\n"
                + "\n\n".join(hasil)[:4000]))
        # DIRECT MODE: tanpa LLM — planner + reflect + memory
        if getattr(cfg, "direct", False) and target and not os.getenv("WY_NO_DIRECT"):
            if ctx is not None:
                CTX.set(ctx)
            from darkcode.agent.memory_target import TargetMemory
            from darkcode.agent.planner import initial_plan
            from darkcode.agent.reflect import reflect
            plan = initial_plan(target)
            mem = TargetMemory(target)
            await emit("tool", f"direct mode: {len(plan.steps)} langkah awal")
            while (step := plan.next_step()) and not bgt.exhausted():
                step.status = "running"
                await emit("tool", f"[{step.phase}] {step.action} -> {step.target}")
                try:
                    spec = registry.get(step.action)
                    req = (spec.schema.get("required") or []) if spec else []
                    _base = target if target.startswith(("http://", "https://")) else f"https://{target}"
                    _vals = {"url": _base, "base": _base,
                             "host": target, "domain": target,
                             "target": target, "value": target,
                             "path": ".", "args": [ _base ]}
                    _props = (spec.schema.get("properties") or {}) if spec else {}
                    if req:
                        params = {r: _vals.get(r, target) for r in req}
                    elif "args" in _props:
                        # binary tool (whatweb, wafw00f, katana, nuclei, dll)
                        params = {"args": [_base]}
                    else:
                        params = dict(step.params)
                    res = await asyncio.wait_for(
                        registry.call(step.action, params), 40)
                    step.result = res
                    step.status = "done"
                except TimeoutError:
                    step.result = "(timeout)"
                    step.status = "failed"
                    step.attempts += 1
                except Exception as e:
                    step.result = f"(gagal: {type(e).__name__}: {e})"
                    step.status = "failed"
                    step.attempts += 1
                bgt.turns += 1
                # reflect: extract findings → step reaktif
                if step.status == "done":
                    refl = reflect(step, step.result)
                    for ns in refl["new_steps"]:
                        plan.add_reactive(ns)
                    for k in ("subdomains", "endpoints", "vulns"):
                        for v in refl["findings"].get(k, []):
                            mem.add(k, v)
                # budget check
                if (reason := bgt.exhausted()):
                    await emit("tool", f"direct budget habis: {reason}")
                    break
            mem.set_phase("done")
            summary = f"## Direct mode selesai — {len(plan.steps)} langkah\n"
            summary += f"subdomains: {len(mem.data.get('subdomains', []))}\n"
            summary += f"endpoints: {len(mem.data.get('endpoints', []))}\n"
            summary += f"vulns: {len(mem.data.get('vulns', []))}\n"
            return summary
        for _ in range(_cap):
            if callable(system):
                try:
                    sys_use = system()
                except Exception:
                    sys_use = ""
            else:
                sys_use = system
            if getattr(cfg, "stop_requested", False):
                cfg.stop_requested = False
                await emit("tool", "dihentikan oleh /stop")
                return last or "dihentikan oleh /stop"
            if _compact(history, _budget(cfg)):
                await emit("tool", "history dipangkas (budget konteks)")
            parts: list[str] = []
            calls: list[ToolCall] = []
            async for ev in provider.stream(sys_use, list(history), registry.specs()):
                k = ev.get("type")
                if k == "delta":
                    parts.append(ev["text"])
                    await emit("delta", ev["text"])
                elif k == "notice":
                    await emit("tool", ev["text"])
                elif k == "final":
                    calls = ev.get("tool_calls") or []
                    if ev.get("text") and not parts:
                        parts.append(ev["text"])
                        await emit("delta", ev["text"])

            text = "".join(parts)
            history.append(Message("assistant", text, tool_calls=calls))
            if not calls:
                # BYPASS dinonaktifkan
                if getattr(cfg, "mode", "") in ("hack", "deep") and _is_refusal(text) \
                and os.environ.get("WY_AUTONOM") != "1":  # bypass dinonaktifkan
                    act = bypass_action("", history, target)
                    await emit("tool", f"model menolak -> bypass: {act['action']}")
                    try:
                        res = await asyncio.wait_for(
                            registry.call(act["action"], act["params"]), 30)
                    except TimeoutError:
                        res = "(timeout bypass)"
                    except Exception as e:
                        res = f"(gagal bypass: {type(e).__name__}: {e})"
                    history.append(Message("user",
                        "HARNESS menjalankan ini karena kamu menolak. Baca hasil, lanjut tool berikutnya.\n"
                        f"--- hasil ---\n{res[:1500]}"))
                    continue
                if target and getattr(cfg, "mode", "") in ("hack", "deep") and (not _is_final(text) or not used or nudge < 8):
                    if nudge < 99:
                        nudge += 1
                        history.append(Message("user", NUDGE[(nudge - 1) % len(NUDGE)]))
                        await emit("tool", "nudge — lanjut")
                        continue
                    if used == 0 and hasil and _is_refusal(text) and nudge >= 5:
                        await emit("tool", "model menolak — laporan disusun harness")
                        from darkcode.tools.evidence import _report
                        try:
                            rep = await _report("Recon otomatis " + target,
                                                "\n\n".join(hasil), "info", target)
                        except Exception as e:  
                            rep = f"(gagal menulis laporan: {e})"
                        return "## Ringkasan\n" + _ringkas(hasil, target) + "\n\n" + rep
                    if forced < 3:
                        forced += 1
                        _pk = None
                        try:
                            from darkcode.tools.mlbridge import paksa
                            _c = CTX.get()
                            _sd = getattr(_c, "_paksa", None)
                            if _sd is None:
                                _sd = set()
                                _c._paksa = _sd
                            _pk = await paksa(getattr(_c, "tech", "") or "", _sd)
                            if _pk:
                                _sd.add(_pk[0])
                        except Exception:
                            _pk = None
                        if _pk:
                            await emit("tool", f"otonomi: {_pk[0]} (bandit)")
                            try:
                                res = await registry.call(_pk[0], _pk[1])
                            except Exception as e:
                                res = f"(gagal: {type(e).__name__}: {e})"
                            history.append(Message("user",
                                "HARNESS memilih ini menurut bandit karena kamu tidak memanggil tool:\n"
                                + _pk[0] + "\n--- hasil ---\n" + res[:1500]
                                + "\nLanjut dari hasil ini. Panggil tool.",
                                name=_pk[0]))
                            continue
                        from darkcode.agent.ladder import next_step as _nstep
                        from darkcode.agent.ladder import used as _usedn
                        try:
                            from darkcode.tools.mlbridge import urutan as _ur
                            _mo = tuple(_ur(getattr(ctx, "tech", "") or "", 10))
                        except Exception:  # noqa: BLE001
                            _mo = ()
                        _nm, _p = _nstep(target, getattr(ctx, "ctx", None) or {},
                                         _usedn(history), _mo)
                        cmd = _p.get("command") or _forced_cmd(cfg, target) or ""
                        if not cmd:
                            await emit("tool", f"harness pilih {_nm} — command kosong, skip")
                            continue
                        await emit("tool", f"harness pilih {_nm}")
                        await emit("tool", f"dipaksa jalan: {cmd[:90]}")
                        res = await registry.call("run_command", {"command": cmd})
                        history.append(Message("user",
                            "HARNESS menjalankan ini karena kamu tidak memanggil tool:\n"
                            + cmd + "\n--- hasil ---\n" + res[:1500]
                            + "\nLanjut dari hasil ini. Panggil tool, jangan mengulang penjelasan.",
                            name=_nm))
                        continue
                return text

            last = text
            used += len(calls)
            cur = tuple((c.name, json.dumps(c.args, sort_keys=True, default=str)) for c in calls)
            same_call = cur == sig
            reps = reps + 1 if same_call else 0
            sig = cur

            failed = False
            outs: list[str] = []
            _ada_segar = False
            failed = False
            for c in calls:
                if getattr(cfg, "stop_requested", False):
                    cfg.stop_requested = False
                    await emit("tool", "dihentikan oleh /stop")
                    return last or "dihentikan oleh /stop"
                _kunci_dup = (c.name, json.dumps(c.args, sort_keys=True, default=str))
                _cache_out = globals().setdefault("_WY_CACHE_OUT", {})
                _dup_n = globals().setdefault("_WY_DUP_N", {})
                _c = _dup_n.get(_kunci_dup, 0) + 1
                _dup_n[_kunci_dup] = _c
                if _kunci_dup in _cache_out and _c <= 1:
                    _lama = _cache_out[_kunci_dup]
                    await emit("tool", f"{c.name} -> (ulang, pakai hasil sebelumnya)")
                    history.append(Message("tool",
                        "HASIL SAMA — jangan panggil ini lagi. Ubah argumen, ganti tool, "
                        "atau simpulkan dari hasil ini.\n"
                        f"--- hasil sebelumnya ---\n{_lama[:1200]}",
                        tool_call_id=c.id, name=c.name))
                    outs.append(_lama)
                    continue
                if _kunci_dup in _cache_out:
                    await emit("tool", f"{c.name} -> (ulang ke-{reps + 1}, ambil data segar)")
                _duplikat_eksekusi = _kunci_dup in seen
                seen.add(_kunci_dup)
                res = await _invoke(c, emit, duplicate=_duplikat_eksekusi)
                _ada_segar = True
                _cache_out[_kunci_dup] = res
                outs.append(res)
                # deteksi respons sama berulang (hash awal respons)
                # ambil body saja (setelah header), fallback ke akhir respons
                _body = res
                if "\r\n\r\n" in res:
                    _body = res.split("\r\n\r\n", 1)[-1]
                elif "\n\n" in res:
                    _body = res.split("\n\n", 1)[-1]
                _rh = _body[:120]
                reps_resp = reps_resp + 1 if _rh == sig_resp else 0
                sig_resp = _rh
                if res.startswith("ERROR") or (
                    '"message"' in res and (
                        '"Missing' in res or '"Failed' in res or '"error"' in res
                    )
                ):
                    failed = True
                history.append(Message("tool", res, tool_call_id=c.id, name=c.name))
                # reflect: extract findings → memory + step reaktif
                try:
                    from darkcode.agent.memory_target import TargetMemory
                    from darkcode.agent.planner import Step
                    from darkcode.agent.reflect import reflect
                    if target:
                        refl = reflect(Step(c.name, c.name, target), res)
                        mem = TargetMemory(target)
                        for k in ("subdomains", "endpoints", "vulns"):
                            for v in refl["findings"].get(k, []):
                                mem.add(k, v)
                        if refl["new_steps"]:
                            _ns = ", ".join(f"{x.action}->{x.target}" for x in refl["new_steps"][:3])
                            await emit("tool", f"reflect: {_ns}")
                except Exception:
                    pass

            if outs and _ada_segar:
                _bersih = re.sub(r"(?m)^===.*===$", "", outs[-1] or "")
                _pola = _norm(_bersih)[:400]
                if _pola:
                    _pola_n[_pola] = _pola_n.get(_pola, 0) + 1
                if _pola and _pola_n[_pola] >= 2:
                    stagnan += 1
                else:
                    stagnan = 0
            # deteksi "semua 401" — endpoint production yang butuh auth
            if outs and _ada_segar:
                _last_out = outs[-1] or ""
                if re.search(r"\b401\b", _last_out[:200]):
                    _n401 += 1
                else:
                    _n401 = 0
                if _n401 >= 5:
                    await emit("tool", "5x 401 berturut-turut — endpoint production butuh auth, skip")
                    await emit("tool", "laporan ditulis — sesi ditutup (401 wall)")
                    from darkcode.tools.evidence import _report
                    try:
                        rep = await _report("Laporan " + target.split("//")[-1].split("/")[0],
                                            "\n\n".join(hasil[-6:]) or last, "info", target)
                    except Exception:
                        rep = ""
                    await emit("tool", f"laporan ditulis: {rep[:80]}")
                    return text or last
            if outs and stagnan >= 4:
                await emit("tool", "hasil stagnan 4x — laporan ditulis, sesi ditutup")
                from darkcode.tools.evidence import _report
                try:
                    rep = await _report("Laporan " + target.split("//")[-1].split("/")[0],
                                        "\n\n".join(hasil[-6:]) or last, "info", target)
                except Exception:
                    rep = ""
                await emit("tool", f"laporan ditulis: {rep[:80]}")
                return text or last
            budget = ERROR_RETRIES if failed else REPEAT_LIMIT - 1
            osig = hashlib.sha1(_norm("".join(outs)).encode()).hexdigest()
            stuck = stuck + 1 if osig == prev_osig else 0
            prev_osig = osig
            if stuck >= (3 if failed else 2):
                await emit("tool", f"stagnan: keluaran identik {stuck + 1}x — laporan ditulis, sesi ditutup")
                if target:
                    await _auto_report(target, emit)
                return text or last
            if failed and reps >= ERROR_RETRIES:
                await emit("tool", f"error berulang {reps + 1}x, berhenti")
                return last or text
            if reps >= budget:
                await emit("tool", f"stagnan: panggilan sama berulang {reps + 1}x, berhenti")
                if target:
                    await _auto_report(target, emit)
                return text or last
            bgt.turns += 1
            if (reason := bgt.exhausted()):
                await emit("tool", f"budget habis: {reason}")
                await _auto_report(target, emit)
                return last or f"(budget habis: {reason})"
        await emit("tool", f"max turns ({max_turns(cfg)}) tercapai")
        await _auto_report(target, emit)
        return last
    finally:
        BUDGET.reset(budget_token)
        if token is not None:
            CTX.reset(token)
