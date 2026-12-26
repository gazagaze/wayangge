"""Tool pembungkus binary: semua nama di catalog.BIN yang belum punya tool python."""
from __future__ import annotations

import asyncio
import shlex
import shutil
from pathlib import Path

VENV_BIN = Path(__file__).resolve().parents[2] / ".venv" / "bin"

from darkcode.tools.base import REGISTRY, ToolSpec

TIMEOUT = 120
LONG = {"responder_start": 25, "burp_start": 15, "msf_search": 45,
        "msf_run": 90, "searchsploit_find": 20, "sqlmap_scan": 150,
        "gau_urls": 45, "whatweb": 30, "wafw00f": 40}

# nama_tool: (kandidat binary, argv dasar dengan {t} sebagai target, deskripsi)
SPECS = {
 "masscan_scan": (("masscan",), ["-p1-65535", "--rate", "2000", "{t}"], "Masscan seluruh port, kasar dan cepat."),
 "naabu_scan": (("naabu",), ["-host", "{t}"], "Naabu scan port pada satu host."),
 "dnsx_resolve": (("dnsx",), ["-silent", "-a", "-resp", "-l", "{t}"], "Resolve massal dari file daftar."),
 "katana_crawl": (("katana",), ["-u", "{t}", "-silent", "-jc", "-d", "3"], "Crawl endpoint dan JS."),
 "gau_urls": (("gau",), ["{t}"], "Ambil URL historis dari arsip publik."),
 "sslscan_host": (("sslscan",), ["{t}"], "Cipher dan sertifikat TLS."),
 "testssl_host": (("testssl.sh", "testssl"), ["--quiet", "{t}"], "Audit TLS mendalam."),
 "sslyze_host": (("sslyze",), ["--regular", "{t}"], "Audit TLS via sslyze."),
 "dalfox_xss": (("dalfox",), ["url", "{t}"], "Konfirmasi XSS dengan dalfox."),
 "kxss_reflect": (("kxss",), ["{t}"], "Cari refleksi parameter."),
 "arjun_params": (("arjun",), ["-u", "{t}", "-m", "GET,POST"], "Enumerasi parameter tersembunyi."),
 "xsstrike_scan": (("xsstrike",), ["-u", "{t}"], "Scan XSS dengan xsstrike."),
 "xsrfprobe_scan": (("xsrfprobe",), ["-u", "{t}"], "Cek CSRF."),
 "commix_scan": (("commix",), ["--url", "{t}", "--batch"], "Uji command injection."),
 "enum4linux_ng": (("enum4linux-ng", "enum4linux"), ["-A", "{t}"], "Enumerasi SMB."),
 "smbmap_list": (("smbmap",), ["-H", "{t}"], "Daftar share SMB."),
 "netexec_run": (("nxc", "netexec"), ["{t}"], "NetExec, argumen bebas."),
 "responder_start": (("responder",), ["-I", "{t}"], "Responder pada interface."),
 "msf_run": (("msfconsole",), ["-q", "-x", "{t}"], "Jalankan perintah msfconsole."),
 "msf_search": (("msfconsole",), ["-q", "-x", "search {t}"], "Cari modul metasploit."),
 "searchsploit_find": (("searchsploit",), ["{t}"], "Cari exploit lokal."),
 "trufflehog_scan": (("trufflehog",), ["filesystem", "{t}", "--only-verified"], "Cari secret di filesystem."),
 "gitleaks_scan": (("gitleaks",), ["detect", "-s", "{t}", "-v"], "Deteksi secret di repo."),
 "jwt_tool_run": (("jwt_tool",), ["{t}"], "Uji JWT."),
 "cewl_words": (("cewl",), ["-d", "2", "{t}"], "Bangun wordlist dari situs."),
 "hashcat_crack": (("hashcat",), ["{t}"], "Crack hash dengan hashcat."),
 "john_crack": (("john",), ["{t}"], "Crack hash dengan john."),
 "binwalk_file": (("binwalk",), ["{t}"], "Bedah file firmware."),
 "exiftool_meta": (("exiftool",), ["{t}"], "Baca metadata file."),
 "burp_start": (("burp", "burpsuite"), [], "Jalankan Burp."),
}


def _bin(cands: tuple[str, ...]) -> str | None:
    for c in cands:
        if not c:
            continue
        p = shutil.which(c)
        if p:
            return p
        for d in (VENV_BIN, Path.home() / ".wayangge" / "bin"):
            q = d / c
            if q.is_file():
                return str(q)
    return None


async def _run(name: str, target: str = "", args: str = "") -> str:
    cands, base, _ = SPECS[name]
    exe = _bin(cands)
    if not exe:
        return f"{name}: binary tidak ada ({' / '.join(cands)})."
    argv = [exe] + [a.replace("{t}", target) for a in base if a != "{t}" or target]
    if args:
        argv += shlex.split(args)
    try:
        p = await asyncio.create_subprocess_exec(
            *argv, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT, stdin=asyncio.subprocess.DEVNULL)
    except OSError as e:
        return f"{name}: gagal eksekusi: {e}"
    try:
        out, _ = await asyncio.wait_for(p.communicate(), LONG.get(name, TIMEOUT))
    except TimeoutError:
        p.kill()
        return f"{name}: timeout {LONG.get(name, TIMEOUT)}s, proses dimatikan."
    text = (out or b"").decode("utf-8", "replace")
    return text if text.strip() else f"{name}: selesai, tanpa output (exit {p.returncode})."


def _make(name: str, desc: str):
    async def f(target: str = "", args: str = "") -> str:
        return await _run(name, target, args)
    f.__name__ = name
    return f


SCHEMA = {
    "type": "object",
    "properties": {
        "target": {"type": "string", "description": "URL, host, atau path file"},
        "args": {"type": "string", "description": "argumen tambahan, opsional"},
    },
    "required": ["target"],
}

for _n, (_c, _b, _d) in SPECS.items():
    if _n not in REGISTRY:
        REGISTRY[_n] = ToolSpec(
            name=_n, description=_d, schema=SCHEMA, func=_make(_n, _d),
            danger="safe", category="ext")


def gaps() -> list[str]:
    from darkcode.tools.catalog import BIN
    return [k for k in BIN if k not in REGISTRY]
