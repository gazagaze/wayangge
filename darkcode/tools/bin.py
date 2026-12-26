"""Jembatan binary eksternal ke registry.

Tujuannya cuma satu: nama tool yang dirujuk tool-router.yaml harus bisa
di-resolve dan dijalankan lewat jalur yang sama dengan tool python.
Binary yang namanya sudah dipakai tool python di-skip -- tool python menang.
"""
from __future__ import annotations

import asyncio
import os
import signal
from pathlib import Path

from darkcode.tools.base import REGISTRY, get_ctx, tool
from darkcode.tools.ext import EXTERNAL, have

DEFAULT_TIMEOUT = 300

INSTALL_HINT = {
    "subfinder": "go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest",
    "assetfinder": "go install github.com/tomnomnom/assetfinder@latest",
    "tlsx": "go install github.com/projectdiscovery/tlsx/cmd/tlsx@latest",
    "cdncheck": "go install github.com/projectdiscovery/cdncheck/cmd/cdncheck@latest",
    "katana": "go install github.com/projectdiscovery/katana/cmd/katana@latest",
    "gau": "go install github.com/lc/gau/v2/cmd/gau@latest",
    "gospider": "go install github.com/jaeles-project/gospider@latest",
    "paramspider": "pipx install paramspider",
    "linkfinder": "pipx install linkfinder",
    "arjun": "pipx install arjun",
    "kxss": "go install github.com/Emoe/kxss@latest",
    "xsstrike": "git clone https://github.com/s0md3v/XSStrike && pipx install ./XSStrike",
    "dirsearch": "pipx install dirsearch",
    "gobuster": "go install github.com/OJ/gobuster/v3@latest",
    "feroxbuster": "cargo install feroxbuster",
    "whatweb": "apt install whatweb",
    "wafw00f": "pipx install wafw00f",
    "masscan": "apt install masscan",
    "rustscan": "cargo install rustscan",
    "nmap": "apt install nmap",
    "testssl_sh": "git clone --depth 1 https://github.com/drwetter/testssl.sh",
    "sslyze": "pipx install sslyze",
    "sqlmap": "pipx install sqlmap",
    "subzy": "go install github.com/LukaSikic/subzy@latest",
    "trufflehog": "go install github.com/trufflesecurity/trufflehog/v3@latest",
    "gitleaks": "go install github.com/gitleaks/gitleaks/v8@latest",
    "jwt_tool": "pipx install jwt-tool",
    "hydra": "apt install hydra",
    "crackmapexec": "pipx install crackmapexec",
    "evil-winrm": "gem install evil-winrm",
    "dig": "apt install dnsutils",
    "whois": "apt install whois",
    "anew": "go install github.com/tomnomnom/anew@latest",
    "httpx": "apt install httpx",
}

SCHEMA = {
    "type": "object",
    "properties": {
        "args": {"type": "array", "items": {"type": "string"},
                 "description": "argumen CLI, tanpa nama binary"},
        "timeout": {"type": "integer"},
    },
}

# nama: (deskripsi, timeout, danger)
BINARIES: dict[str, tuple[str, int, str]] = {
    "subjack": ("Deteksi subdomain takeover (fingerprint CNAME).", 300, "network"),
    "dnsx": ("Resolve massal, filter host hidup.", 300, "network"),
    "curl": ("Probe HTTP mentah: header, body, auth endpoint.", 120, "network"),
    "waybackurls": ("Ambil URL historis untuk parameter nyata.", 300, "network"),
    "qsreplace": ("Normalisasi/tukar query string.", 60, "network"),
    "dalfox": ("Scan XSS berbasis parameter.", 600, "network"),
    "ffuf": ("Content discovery / fuzzing path.", 600, "network"),
    "hakrawler": ("Crawl endpoint dari halaman.", 300, "network"),
    "naabu": ("Scan port.", 600, "network"),
    "zaproxy": ("ZAP baseline scan, satu tembak (-cmd), lambat.", 900, "network"),
    "nuclei": ("Scan template (stage terakhir).", 600, "network"),
    "subfinder": ("Enumerasi subdomain passive.", 600, "network"),
    "assetfinder": ("Cari domain/aset terkait.", 300, "network"),
    "amass": ("Enumerasi aset mendalam (lambat).", 900, "network"),
    "tlsx": ("Ambil data sertifikat/SAN.", 300, "network"),
    "cdncheck": ("Deteksi CDN/WAF di depan host.", 180, "network"),
    "katana": ("Crawl endpoint + JS.", 600, "network"),
    "gau": ("Ambil URL historis (getallurls).", 300, "network"),
    "gospider": ("Crawl alternatif berbasis Go.", 600, "network"),
    "paramspider": ("Kumpulkan parameter dari arsip.", 300, "network"),
    "linkfinder": ("Ekstrak endpoint dari file JS.", 300, "network"),
    "arjun": ("Brute parameter tersembunyi.", 600, "network"),
    "gf": ("Filter URL pakai pola (xss, sqli, ssrf).", 60, "network"),
    "kxss": ("Deteksi refleksi param untuk XSS.", 300, "network"),
    "xsstrike": ("Fuzzing XSS lanjutan.", 600, "network"),
    "dirsearch": ("Brute direktori/file.", 600, "network"),
    "gobuster": ("Brute direktori/DNS/vhost.", 600, "network"),
    "feroxbuster": ("Brute rekursif.", 600, "network"),
    "whatweb": ("Fingerprint teknologi web.", 180, "network"),
    "wafw00f": ("Deteksi WAF.", 120, "network"),
    "masscan": ("Scan port sangat cepat.", 600, "network"),
    "rustscan": ("Scan port + serahkan ke nmap.", 600, "network"),
    "nmap": ("Service/versi + NSE.", 900, "network"),
    "testssl_sh": ("Audit cipher/TLS.", 600, "network"),
    "sslyze": ("Analisis TLS terstruktur.", 300, "network"),
    "sqlmap": ("Deteksi + eksploitasi SQLi.", 900, "network"),
    "subzy": ("Cek takeover via fingerprint.", 300, "network"),
    "trufflehog": ("Cari secret bocor.", 600, "network"),
    "gitleaks": ("Audit secret di repo.", 300, "network"),
    "jwt_tool": ("Uji JWT (alg confusion, none).", 300, "network"),
    "hydra": ("Brute login.", 900, "network"),
    "crackmapexec": ("Enumerasi SMB/WinRM.", 600, "network"),
    "evil-winrm": ("Shell WinRM dengan kredensial.", 300, "network"),
    "dig": ("Query DNS.", 60, "network"),
    "whois": ("Data registrasi domain.", 60, "network"),
    "anew": ("Dedupe append ke file.", 60, "network"),
    "httpx": ("Binary httpx.", 300, "network"),
}

def _kill_tree(proc) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (ProcessLookupError, OSError):
        try:
            proc.kill()
        except ProcessLookupError:
            pass

async def _exec(binary: str, args: list[str], timeout: int) -> str:
    ctx = get_ctx()
    cwd = str(ctx.root) if ctx is not None else None
    proc = await asyncio.create_subprocess_exec(
        binary, *args, cwd=cwd, start_new_session=True,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
        return out.decode(errors="replace")
    except (asyncio.TimeoutError, TimeoutError):
        return f"timeout {timeout}s"
    finally:
        if (0 if proc.returncode == 23 else proc.returncode) is None:
            _kill_tree(proc)
        try:
            await asyncio.wait_for(proc.wait(), 5)
        except BaseException:
            pass

def register_binary(name: str, description: str, timeout: int = DEFAULT_TIMEOUT,
                    danger: str = "network") -> None:
    if name in REGISTRY:
        return

    async def run(args: list[str] | None = None, timeout: int = timeout, **kw) -> str:
        kw.pop("reason", None)
        if not have(name):
            install = INSTALL_HINT.get(name) or EXTERNAL.get(name, "lihat dokumentasi resmi")
            return f"ERROR: {name} tidak terpasang.\nInstall: {install}"
        POS = {"url", "target", "host", "domain", "list", "token", "jwt", "u"}
        if not args:
            args = []
            for k, v in kw.items():
                if v in (None, False, ""):
                    continue
                if k in POS:
                    sv = str(v)
                    if k in ("url", "target") and "://" not in sv and not sv.startswith("/"):
                        sv = "https://" + sv
                    args.append(sv)
                elif v is True:
                    args.append("--" + k.replace("_", "-"))
                else:
                    args.extend(["--" + k.replace("_", "-"), str(v)])
        if args and args[0] and not args[0].startswith(("-", "/")) and "://" not in args[0] and "." in args[0]:
            args[0] = "https://" + args[0]
        if not args:
            c = get_ctx()
            t = ""
            if c is not None:
                t = (getattr(c, "target", "") or getattr(c, "url", ""))
            if t:
                t = str(t)
                args = [t if "://" in t else "https://" + t]
            else:
                return f"ERROR: {name} butuh target/url (tidak ada argumen)"

        argv = [str(a) for a in (args or [])]
        out = await _exec(name, argv, timeout)
        return f"[{name} {' '.join(argv)}]\n{out[:8000]}"

    run.__name__ = f"bin_{name.replace('-', '_')}"
    tool(name, description, SCHEMA, danger=danger, category="bin")(run)

for _name, (_desc, _timeout, _danger) in BINARIES.items():
    register_binary(_name, _desc, _timeout, _danger)

def _root() -> Path:
    ctx = get_ctx()
    return ctx.root if ctx is not None else Path.cwd()

@tool("router_map", "Tampilkan aturan routing lapangan yang berlaku.", SCHEMA,
      category="router")
async def router_map() -> str:
    from darkcode.agent import router as rmod

    path = rmod.path_for(_root())
    if path is None:
        return "(tool-router.yaml tidak ditemukan)"
    rules = rmod.load(path)
    bad = rmod.problems(rules)
    warn = rmod.warnings(rules)
    body = rmod.hint(rules)
    if bad:
        body += "\n\nMASALAH:\n" + "\n".join(bad)
    if warn:
        body += "\n\nBELUM TERPASANG:\n" + "\n".join(warn)
    return body

@tool("router_plan", "Pilih aturan routing dari sinyal yang teramati.", {
    "type": "object",
    "properties": {"signal": {"type": "string"}},
    "required": ["signal"],
}, category="router")
async def router_plan(signal: str) -> str:
    from darkcode.agent import router as rmod

    path = rmod.path_for(_root())
    if path is None:
        return "(tool-router.yaml tidak ditemukan)"
    picked = rmod.plan(rmod.load(path), signal)
    lines = []
    for rule in picked:
        line = f"{rule.signal} -> {', '.join(rule.tools)}"
        if rule.mode:
            line += f" ({rule.mode})"
        if rule.reason:
            line += f" -- {rule.reason}"
        lines.append(line)
    return "\n".join(lines) or "(tidak ada aturan cocok)"

try:
    from darkcode.tools.catalog import CATALOG as _CATALOG
except ImportError:
    _CATALOG = {}
for _name, _spec in _CATALOG.items():
    SCHEMA.setdefault(_name, (_spec.desc, _spec.timeout, _spec.danger))
