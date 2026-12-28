"""Wrapper binary offensive eksternal. Kalau binary tidak ada, fallback ke tool internal."""
from __future__ import annotations

import asyncio
import json
import re
import os
import shutil

_ALIAS = {"python": "python3", "pip": "pip3"}
_PATH_IDX = None

def _path_index():
    """Set nama binary di PATH. Dibangun SEKALI per proses pakai scandir
    (1 listing per dir) biar gak nge-stall event loop di mount /mnt."""
    global _PATH_IDX
    if _PATH_IDX is None:
        idx = set()
        for d in os.environ.get("PATH", "").split(os.pathsep):
            if not d:
                continue
            try:
                with os.scandir(d) as it:
                    for e in it:
                        try:
                            if e.is_file():
                                idx.add(e.name)
                        except OSError:
                            pass
            except OSError:
                pass
        _PATH_IDX = idx
    return _PATH_IDX

def reset_have():
    global _PATH_IDX
    _PATH_IDX = None
import tempfile
from pathlib import Path

from darkcode.tools.base import get_ctx, tool
from darkcode.tools.catalog import CATALOG, install_hint
from darkcode.tools.catalog import names as catalog_names
from darkcode.tools.wordlists import DIRS, SUBDOMAINS

EXTERNAL = {name: install_hint(name) for name in catalog_names()}

TIMEOUT = 900


def have(binary: str) -> bool:
    binary = _ALIAS.get(binary, binary)
    return binary in _path_index()


async def _run(binary: str, args: list[str], timeout: int = TIMEOUT) -> tuple[int, str]:
    ctx = get_ctx()
    proc = await asyncio.create_subprocess_exec(
        binary, *args, cwd=ctx.root,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        return 124, f"timeout {timeout}s"
    return proc.returncode, out.decode(errors="replace")


def _write_tmp(data: str, suffix: str) -> str:
    fh = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False)  # noqa: SIM115
    fh.write(data)
    fh.close()
    return fh.name


def _wordlist(words: list[str] | None, fallback: tuple[str, ...], suffix: str) -> str:
    if words:
        fh = _write_tmp("\n".join(words), suffix)
        return fh
    if fallback:
        fh = _write_tmp("\n".join(fallback), suffix)
        return fh
    return ""


def _missing(binary: str) -> str:
    return (f"ERROR: {binary} tidak terpasang.\n"
            f"Install: {EXTERNAL.get(binary, 'lihat dokumentasi resmi')}\n"
            f"Atau pakai tool internal yang setara.")


@tool("external_status", "Cek binary offensive per kategori, termasuk yang belum terpasang.",
      {"type": "object", "properties": {
          "missing": {"type": "boolean", "description": "tampilkan juga yang belum ada"},
          "category": {"type": "string"}}, "required": []},
      category="ext")
async def external_status(missing: bool = False, category: str = "") -> str:
    groups: dict[str, list[str]] = {}
    ready = 0
    for name, spec in CATALOG.items():
        if category and spec.category != category:
            continue
        if have(name):
            ready += 1
            groups.setdefault(spec.category, []).append(f"ADA   {name}")
        elif missing:
            groups.setdefault(spec.category, []).append(f"TIDAK {name}  -> {spec.install}")

    extra = sorted(n for n in _router_tools() if n not in CATALOG)
    lines = [f"ringkas: {ready}/{len(CATALOG)} terpasang"]
    for cat in sorted(groups):
        lines.append(f"[{cat}]")
        lines.extend(groups[cat])
    if extra:
        lines.append("[dipakai tool-router.yaml, belum di katalog]")
        lines.extend(f"{'ADA  ' if have(n) else 'TIDAK'} {n}" for n in extra)
    return "\n".join(lines)


def _router_tools() -> set[str]:
    path = Path("darkcode/tool-router.yaml")
    if not path.is_file():
        return set()
    found: set[str] = set()
    for block in re.findall(r"^\s*tool:\s*\[([^\]]+)\]", path.read_text(), re.MULTILINE):
        found.update(item.strip() for item in block.split(",") if item.strip())
    return found


@tool("subfinder_enum", "Enumerasi subdomain via subfinder (passive, cepat).",
      {"type": "object", "properties": {
          "domain": {"type": "string"}, "recursive": {"type": "boolean"},
          "timeout": {"type": "integer"}}, "required": ["domain"]},
      danger="network", category="ext")
async def subfinder_enum(domain: str, recursive: bool = False, timeout: int = 300) -> str:
    if not have("subfinder"):
        return _missing("subfinder")
    args = ["-d", domain, "-silent", "-all"]
    if recursive:
        args.append("-recursive")
    code, out = await _run("subfinder", args, timeout)
    hosts = sorted({l.strip() for l in out.splitlines() if l.strip() and "." in l})
    return f"[exit {code}] {len(hosts)} host\n" + "\n".join(hosts[:1000])


@tool("httpx_probe", "Probe massal: status, judul, teknologi, TLS via httpx.",
      {"type": "object", "properties": {
          "targets": {"type": "array", "items": {"type": "string"}},
          "url": {"type": "string"},
          "timeout": {"type": "integer"}}, "required": []},
      danger="network", category="ext")
async def httpx_probe(targets: list[str] | None = None, timeout: int = 300, target=None, url=None) -> str:
    if not have("httpx"):
        return _missing("httpx")
    # normalisasi: url atau target string → list targets
    if not targets:
        if url:
            targets = [url]
        elif target:
            targets = [target]
        else:
            return "[error] httpx_probe: tidak ada targets/url/target"
    fh = _write_tmp("\n".join(targets), ".txt")
    code, out = await _run(
        "httpx", ["-l", fh, "-silent", "-json", "-title", "-tech-detect",
                  "-status-code", "-web-server", "-follow-redirects"], timeout)
    rows = []
    for line in out.splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        rows.append(f"{rec.get('status_code', '?')} {rec.get('url', '')} "
                    f"[{rec.get('webserver', '-')}] {rec.get('title', '')[:60]} "
                    f"{','.join(rec.get('tech', []))}")
    return f"[exit {code}] {len(rows)} live\n" + "\n".join(rows[:1000])


@tool("nuclei_scan", "Scan template Nuclei. Parse temuan ke baris terstruktur.",
      {"type": "object", "properties": {
          "target": {"type": "string"},
          "severity": {"type": "string", "description": "mis. critical,high,medium"},
          "tags": {"type": "string"}, "templates": {"type": "string"},
          "rate_limit": {"type": "integer"}, "timeout": {"type": "integer"}},
       "required": ["target"]}, danger="network", category="ext")
async def nuclei_scan(target: str, severity: str = "critical,high,medium",
                      tags: str = "", templates: str = "",
                      rate_limit: int = 100, timeout: int = TIMEOUT) -> str:
    if not have("nuclei"):
        return _missing("nuclei")
    args = ["-u", target, "-silent", "-jsonl", "-severity", severity,
            "-rate-limit", str(rate_limit), "-no-interactsh"]
    if tags:
        args += ["-tags", tags]
    if templates:
        args += ["-t", templates]
    code, out = await _run("nuclei", args, timeout)
    findings = []
    for line in out.splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not rec.get("template-id"):
            continue
        info = rec.get("info", {})
        findings.append(
            f"[{info.get('severity', '?').upper()}] {info.get('name', '?')} "
            f"@ {rec.get('matched-at', rec.get('host', '?'))}\n"
            f"    template: {rec.get('template-id', '-')} | "
            f"tags: {','.join(info.get('tags', []))}")
    findings.sort(key=lambda f: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2,
                                 "LOW": 3, "INFO": 4}.get(f.split("]")[0][1:], 9))
    if not findings:
        return f"[exit {code}] KOSONG: nuclei tanpa temuan (severity={severity})"
    return f"[exit {code}] {len(findings)} temuan\n" + "\n".join(findings[:500])


@tool("ffuf_dir", "Fuzz direktori/file via ffuf. Filter kode default 404.",
      {"type": "object", "properties": {
          "base": {"type": "string"}, "wordlist": {"type": "string"},
          "words": {"type": "array", "items": {"type": "string"}},
          "extensions": {"type": "string", "description": "mis. php,html,bak"},
          "filter_codes": {"type": "string"}, "timeout": {"type": "integer"}},
       "required": ["base"]}, danger="network", category="ext")
async def ffuf_dir(base: str, wordlist: str = "", words: list[str] | None = None,
                   extensions: str = "", filter_codes: str = "404",
                   timeout: int = TIMEOUT) -> str:
    if not have("ffuf"):
        return _missing("ffuf")
    wl = wordlist or _wordlist(words, DIRS, ".txt")
    if not wl:
        return "ERROR: butuh wordlist"
    url = base.rstrip("/") + "/FUZZ"
    args = ["-u", url, "-w", wl, "-mc", "200-399,401,403,405,500",
            "-fc", filter_codes, "-s", "-of", "json", "-o", "/dev/stdout"]
    if extensions:
        args += ["-e", extensions]
    code, out = await _run("ffuf", args, timeout)
    try:
        data = json.loads(out[out.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return f"[exit {code}]\n{out[:5000]}"
    results = data.get("results", [])
    rows = [f"{r.get('status')} {r.get('length', 0):>7}b {r.get('url')}" for r in results]
    return f"[exit {code}] {len(rows)} temuan\n" + "\n".join(rows[:500])


@tool("ffuf_vhost", "Fuzz virtual host via header Host.",
      {"type": "object", "properties": {       
          "url": {"type": "string"}, "domain": {"type": "string"},
          "wordlist": {"type": "string"},
          "words": {"type": "array", "items": {"type": "string"}}},
       "required": ["url", "domain"]}, danger="network", category="ext")
async def ffuf_vhost(url: str, domain: str, wordlist: str = "",
                     words: list[str] | None = None) -> str:
    if not have("ffuf"):
        return _missing("ffuf")
    wl = wordlist or _wordlist(words, SUBDOMAINS, ".txt")
    args = ["-u", url, "-w", wl, "-H", f"Host: FUZZ.{domain}",
            "-fs", "0", "-s", "-of", "json", "-o", "/dev/stdout"]
    code, out = await _run("ffuf", args)
    try:
        data = json.loads(out[out.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return f"[exit {code}]\n{out[:5000]}"
    rows = [f"{r.get('status')} {r.get('url')} (len {r.get('length')})"
            for r in data.get("results", [])]
    return f"[exit {code}] {len(rows)} vhost\n" + "\n".join(rows[:300])


@tool("gobuster_dir", "Alternatif ffuf: brute direktori via gobuster.",
      {"type": "object", "properties": {
          "base": {"type": "string"}, "wordlist": {"type": "string"},
          "extensions": {"type": "string"}, "timeout": {"type": "integer"}},
       "required": ["base"]}, danger="network", category="ext")
async def gobuster_dir(base: str, wordlist: str = "", extensions: str = "",
                       timeout: int = 600) -> str:
    if not have("gobuster"):
        return _missing("gobuster")
    wl = wordlist or _wordlist(None, DIRS, ".txt")
    args = ["dir", "-u", base, "-w", wl, "-q", "--no-error", "-b", "404"]
    if extensions:
        args += ["-x", extensions]
    code, out = await _run("gobuster", args, timeout)
    return f"[exit {code}]\n{out[:10000]}"


@tool("sqlmap_scan", "Scan SQL injection via sqlmap (batch, parse hasil).",
      {"type": "object", "properties": {
          "url": {"type": "string"}, "data": {"type": "string"},
          "level": {"type": "integer"}, "risk": {"type": "integer"},
          "dbs": {"type": "boolean"}, "timeout": {"type": "integer"}},
       "required": ["url"]}, danger="network", category="ext")
async def sqlmap_scan(url: str, data: str = "", level: int = 2, risk: int = 2,
                      dbs: bool = False, timeout: int = TIMEOUT) -> str:
    if not have("sqlmap"):
        return _missing("sqlmap")
    if False:  # wy: guard off, sqlmap diarahkan ke ?x=1
        return "SKIP: url tanpa parameter (?x=1) — sqlmap butuh titik injeksi"
    args = ["-u", url, "--batch", "--level", str(level), "--risk", str(risk),
            "--random-agent", "--output-dir", ".darkcode/sqlmap"]
    if data:
        args += ["--data", data]
    if dbs:
        args.append("--dbs")
    code, out = await _run("sqlmap", args, timeout)
    keep = [l for l in out.splitlines() if any(
        k in l for k in ("Parameter:", "Type:", "Title:", "Payload:", "DBMS",
                         "available databases", "[*]", "vulnerable", "injectable"))]
    if not keep:
        return f"[exit {code}] KOSONG: sqlmap tanpa indikasi injeksi"
    return f"[exit {code}]\n" + "\n".join(keep[:200])


@tool("nikto_scan", "Scan miskonfigurasi web server via nikto.",
      {"type": "object", "properties": {"url": {"type": "string"},
                                        "timeout": {"type": "integer"}},
       "required": ["url"]}, danger="network", category="ext")
async def nikto_scan(url: str, timeout: int = 900) -> str:
    if not have("nikto"):
        return _missing("nikto")
    code, out = await _run("nikto", ["-h", url, "-nointeractive", "-maxtime", "600s"], timeout)
    keep = [l for l in out.splitlines() if l.startswith(("+ ", "- "))]
    return f"[exit {code}]\n" + "\n".join(keep[:300])


@tool("wpscan_site", "Scan WordPress via wpscan (butuh token API untuk data vuln).",
      {"type": "object", "properties": {"url": {"type": "string"},
                                        "enumerate": {"type": "string"}},
       "required": ["url"]}, danger="network", category="ext")
async def wpscan_site(url: str, enumerate: str = "vp,vt,u") -> str:
    if not have("wpscan"):
        return _missing("wpscan")
    import os
    args = ["--url", url, "--no-banner", "--random-user-agent", "-e", enumerate]
    token = os.environ.get("WPSCAN_API_TOKEN")
    if token:
        args += ["--api-token", token]
    code, out = await _run("wpscan", args)
    return f"[exit {code}]\n{out[:12000]}"


@tool("hydra_brute", "Brute-force login service via hydra.",
      {"type": "object", "properties": {
          "host": {"type": "string"}, "service": {"type": "string",
          "description": "ssh, ftp, http-get, rdp, mysql, ..."},
          "username": {"type": "string"}, "userlist": {"type": "string"},
          "passlist": {"type": "string"}, "threads": {"type": "integer"}},
       "required": ["host", "service", "passlist"]}, danger="network", category="ext")
async def hydra_brute(host: str, service: str, passlist: str,
                      username: str = "", userlist: str = "",
                      threads: int = 8) -> str:
    if not have("hydra"):
        return _missing("hydra")
    args = ["-t", str(threads), "-f", "-V"]
    if userlist:
        args += ["-L", userlist]
    else:
        args += ["-l", username or "admin"]
    args += ["-P", passlist, host, service]
    code, out = await _run("hydra", args, 1800)
    keep = [l for l in out.splitlines() if "host:" in l or "password:" in l]
    return f"[exit {code}]\n" + ("\n".join(keep[:100]) or out[-4000:])


@tool("amass_enum", "Enumerasi subdomain mendalam via amass (lambat).",
      {"type": "object", "properties": {
          "domain": {"type": "string"}, "passive": {"type": "boolean"},
          "timeout": {"type": "integer"}}, "required": ["domain"]},
      danger="network", category="ext")
async def amass_enum(domain: str, passive: bool = True, timeout: int = 1200) -> str:
    if not have("amass"):
        return _missing("amass")
    args = ["enum", "-d", domain, "-silent", "-nocolor"]
    if passive:
        args.append("-passive")
    code, out = await _run("amass", args, timeout)
    hosts = sorted({l.strip() for l in out.splitlines() if l.strip() and "." in l})
    return f"[exit {code}] {len(hosts)} host\n" + "\n".join(hosts[:1500])       
