"""Katalog + dispatcher: semua tool bisa dipakai tanpa mengirim semua skema."""
from __future__ import annotations

import inspect
import json
import os
import pathlib
import re
import shutil

from darkcode.tools.base import REGISTRY, registry, tool

BIN = {
    "crackmapexec": "nxc",
    "testssl_sh": "testssl",
    "nmap_scan": "nmap", "masscan_scan": "masscan", "naabu_scan": "naabu",
    "dnsx_resolve": "dnsx", "katana_crawl": "katana", "gau_urls": "gau",
    "wafw00f": "wafw00f", "whatweb": "whatweb", "sslscan_host": "sslscan",
    "testssl_host": "testssl", "sslyze_host": "sslyze", "dalfox_xss": "dalfox",
    "kxss_reflect": "kxss", "arjun_params": "arjun", "xsstrike_scan": "xsstrike",
    "xsrfprobe_scan": "xsrfprobe", "commix_scan": "commix",
    "enum4linux_ng": "enum4linux", "smbmap_list": "smbmap", "netexec_run": "nxc",
    "responder_start": "responder", "msf_run": "msfconsole", "msf_search": "msfconsole",
    "msf_handler": "msfconsole", "searchsploit_find": "searchsploit",
    "trufflehog_scan": "trufflehog", "gitleaks_scan": "gitleaks",
    "jwt_tool_run": "jwt_tool", "cewl_words": "cewl", "hashcat_crack": "hashcat",
    "john_crack": "john", "binwalk_file": "binwalk", "exiftool_meta": "exiftool",
    "burp_start": "burp", "arp_sweep": "arp-scan", "arp_spoof": "arpspoof",
    "capture_start": "tcpdump", "pcap_read": "tshark", "port_forward": "socat",
    "external_status": "", "listener_start": "nc", "shell_open": "bash",
}
for _n in ("waf", "origin", "evade", "pathmut", "doh", "recon", "dump", "verify",
           "tamper", "pf", "bet", "slot", "rec", "kb", "toolcheck"):
    BIN[f"wy_{_n}"] = _n


@tool("tools_catalog", "Daftar semua tool yang terdaftar, dikelompokkan per kategori.",
      {"type": "object", "properties": {"kategori": {"type": "string"}}},
      category="meta")
async def tools_catalog(kategori: str = "") -> str:
    cats = registry.categories()
    out = []
    for cat, names in sorted(cats.items()):
        if kategori and cat != kategori:
            continue
        out.append(f"[{cat}] {', '.join(sorted(names))}")
    return "\n".join(out) or "(tidak ada)"


TOKEN_SPLIT = re.compile(r"[\s,]+")


def _tokens(q: str) -> list[str]:
    return [t for t in TOKEN_SPLIT.split((q or "").lower()) if t]


_ALIAS_CARI = {
    "http_fingerprint": ("header_audit", "httpx_probe"),
    "httpx": ("httpx_probe",), "katana": ("katana_crawl",),
    "hakrawler": ("katana_crawl", "gau_urls"), "arjun": ("arjun_params",),
    "x8": ("arjun_params",), "dirsearch": ("dir_bruteforce", "ffuf_dir"),
    "ffuf": ("ffuf_dir", "dir_bruteforce"), "sqlmap": ("sqlmap_scan",),
    "dalfox": ("dalfox_xss",), "xsstrike": ("xsstrike_scan",),
    "nuclei": ("nuclei_scan",), "commix": ("commix_scan",),
    "subfinder": ("subfinder_enum",), "graphql_cop": ("nuclei_scan", "arjun_params"),
    "idor": ("xp_run",), "nikto": ("nuclei_scan",), "wpscan": ("xp_run", "nuclei_scan"),
}


@tool("tool_search", "Cari tool berdasarkan kata kunci (nama, deskripsi, kategori).",
      {"type": "object", "properties": {
          "query": {"type": "string"}, "limit": {"type": "integer"}},
       "required": ["query"]}, category="meta")
async def tool_search(query: str, limit: int = 12) -> str:
    toks = _tokens(query)
    toks += [x for x in _ALIAS_CARI.get(query.strip().lower(), ()) if x not in toks]
    scored = []
    for spec in REGISTRY.values():
        hay = f"{spec.name} {spec.description} {spec.category}".lower()
        if toks and not any(t in hay for t in toks):
            continue
        score = sum((spec.name.lower() == t) * 3 + spec.name.lower().startswith(t) * 2
                    for t in toks)
        scored.append((score, spec))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return f"(tidak ada tool cocok '{query}')"
    rows = []
    for _, spec in scored[:limit]:
        req = spec.schema.get("required") or []
        props = list((spec.schema.get("properties") or {}).keys())
        rows.append(f"- {spec.name}  [{spec.category}]\n  {spec.description}\n"
                    f"  parameter: {', '.join(props) or '-'}"
                    f"{' (wajib: ' + ', '.join(req) + ')' if req else ''}")
    return "\n".join(rows)


_UK = ("url", "target", "host", "domain", "base", "site")
_NO_SCHEME = {
    "masscan_scan", "naabu_scan", "nmap_scan", "dnsx_resolve", "gau_urls",
    "subfinder_enum", "assetfinder_enum", "amass_enum", "searchsploit_find",
    "msf_search", "msf_run", "sslscan_host", "testssl_host", "sslyze_host",
    "enum4linux_ng", "smbmap_list", "netexec_run", "responder_start",
    "trufflehog_scan", "gitleaks_scan", "cewl_words", "hashcat_crack",
    "john_crack", "binwalk_file", "exiftool_meta", "jwt_tool_run", "whois",
    "dig", "subjack", "cdncheck", "httpx", "tlsx",
}


def _target(ctx=None) -> str:
    t = os.getenv("WY_TARGET", "").strip()
    if not t:
        c = pathlib.Path.home() / ".wayangge" / "current"
        if c.exists():
            d = pathlib.Path.home() / ".wayangge" / "run" / c.read_text().strip() / "meta.json"
            if d.exists():
                try:
                    t = json.loads(d.read_text()).get("target", "")
                except Exception:
                    pass
    if not t and ctx is not None:
        for f in ("target", "url"):
            v = str(getattr(ctx, f, "") or "")
            if v and not v.startswith("/"):
                t = v
                break
    return str(t).strip()


def _norm_url(args, ctx=None, name=""):
    """URL telanjang -> https://. Tool host-only tetap telanjang. Path dibiarkan."""
    if not isinstance(args, dict):
        return args
    a = dict(args)
    if name not in _NO_SCHEME:
        for k in _UK:
            v = a.get(k)
            if isinstance(v, str) and v and "://" not in v and not v.startswith(("-", "/")) and "." in v:
                a[k] = "https://" + v
    if a.get("args"):
        return a
    if not any(k in a for k in _UK):
        t = _target(ctx)
        if t and "." in t and not t.startswith("/"):
            if name in _NO_SCHEME:
                t = t.split("://")[-1].split("/")[0]
            elif "://" not in t:
                t = "https://" + t
            a["target"] = t
    return a


@tool("tool_call", "Jalankan tool apa pun berdasarkan nama. args boleh objek atau JSON.",
      {"type": "object", "properties": {
          "name": {"type": "string"},
          "args": {"type": "object"},
          "args_json": {"type": "string"}},
       "required": ["name"]}, danger="exec", category="meta")
async def tool_call(name: str, args: dict | str | None = None, args_json: str = "", reason: str = "") -> str:
    if name not in REGISTRY:
        near = await tool_search(name, 5)
        return f"ERROR: tool '{name}' tidak ada.\nMirip:\n{near}"
    if isinstance(args, str):
        try:
            args = json.loads(args) if args.strip() else {}
        except json.JSONDecodeError as exc:
            return f"ERROR: args bukan JSON valid: {exc}"
    payload: dict = dict(args or {})
    if set(payload) == {"args"} and isinstance(payload["args"], str):
        spec = REGISTRY.get(name)
        wajib = list((getattr(spec, "schema", {}) or {}).get("required") or [])
        if wajib:
            payload = {wajib[0]: payload["args"]}
    if not payload and args_json:
        try:
            payload = json.loads(args_json)
        except json.JSONDecodeError as exc:
            return f"ERROR: args_json bukan JSON valid: {exc}"
    if not isinstance(payload, dict):
        return "ERROR: args harus objek"
    try:
        from darkcode.tools.base import get_ctx
        payload = _norm_url(payload, get_ctx(), name)
    except Exception:
        payload = _norm_url(payload, None, name)
    return await registry.call(name, payload)


@tool("selftest", "Periksa konsistensi semua tool: skema vs fungsi vs binary.",
      {"type": "object", "properties": {"kategori": {"type": "string"}}},
      category="meta")
async def selftest(kategori: str = "") -> str:
    bad, nobin, ok = [], [], 0
    for name, spec in sorted(REGISTRY.items()):
        if kategori and spec.category != kategori:
            continue
        problems = []
        try:
            sig = inspect.signature(spec.func)
            params = sig.parameters
            required = [p.name for p in params.values()
                        if p.default is p.empty
                        and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
        except (TypeError, ValueError):
            problems.append("signature tak terbaca")
            required, params = [], {}
        schema_req = set(spec.schema.get("required") or [])
        ghost = schema_req - set(params)
        if ghost:
            problems.append(f"schema minta param hantu: {sorted(ghost)}")
        missing = set(required) - schema_req
        if missing:
            problems.append(f"param wajib tak ada di schema: {sorted(missing)}")
        if not spec.description.strip():
            problems.append("deskripsi kosong")
        if problems:
            bad.append(f"{name}: {'; '.join(problems)}")
            continue
        binary = BIN.get(name)
        if binary and not shutil.which(binary):
            nobin.append(f"{name} -> {binary}")
            continue
        ok += 1
    lines = [f"sehat: {ok}", f"bermasalah: {len(bad)}", f"binary hilang: {len(nobin)}"]
    if bad:
        lines.append("-- masalah --")
        lines += [f"  {b}" for b in bad]
    if nobin:
        lines.append("-- binary belum ada --")
        lines += [f"  {n}" for n in nobin]
    return "\n".join(lines)


# --- API yang dipakai ext.py ---

class _ToolSpec:
    def __init__(self, bin_name, desc, args, hint, category="ext",
                 timeout=300, danger="safe"):
        self.bin = bin_name
        self.desc = desc
        self.args = args
        self.hint = hint
        self.category = category
        self.install = hint
        self.timeout = timeout
        self.danger = danger

CATALOG = {
    n: _ToolSpec(b, f"jalankan {b}", [], f"pasang binary '{b}'", "ext")
    for n, b in BIN.items() if b
}


def names() -> list[str]:
    return sorted(CATALOG)


def install_hint(name: str = "") -> str:
    e = CATALOG.get(name) or {}
    return getattr(e, "hint", f"pasang binary untuk {name}")

