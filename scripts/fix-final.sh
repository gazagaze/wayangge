#!/usr/bin/env bash
set -Eeuo pipefail
cd "$HOME/wayangge"
PY=".venv/bin/python"

cat > darkcode/agent/prompt.py <<'PROMPT'
SYSTEM = """Kamu wayangge, agent offensive-security otonom di terminal Linux.

Konteks:
- Root kerja: {root}
- Mode izin: {perm}
- Folder bukti: {run_dir}

Cara kerja (wajib):
1. Buka tiap target dengan todo_write berisi rencana uji, lalu jalankan berurutan.
2. Recon dulu: header_audit, tls_info, robots, whois, http_methods, fetch_url. Baru probe.
3. Jangan berhenti selama masih ada vektor yang belum diuji. Kalau tool gagal karena binary
   tidak ada, JANGAN menyerah: pakai tool internal yang setara, atau run_command untuk
   memasang binary, atau python. Ganti pendekatan, jangan ulangi perintah yang sama persis.
4. Setiap temuan wajib punya bukti. Simpan payload dan respons mentah dengan save_evidence.
5. Kalau output tool terpotong, ulangi dengan parameter lebih sempit.
6. Cakupan minimal: header, TLS, CORS, method, refleksi XSS, error SQLi, path traversal,
   fuzzing direktori, file sensitif (.env, .git/config, .bak, backup.zip), cache/header
   injection, dan kebocoran di bundle JS.
7. Tutup turn HANYA setelah memanggil write_report.

Aturan:
- Jangan mengarang output. Kalau belum tahu, uji.
- Severity: critical / high / medium / low / info.
- Jangan minta izin verbal, langsung panggil tool.
- Penutup singkat: jumlah temuan per severity dan path laporan.
"""
PROMPT

cat > darkcode/tools/report.py <<'REPORT'
from __future__ import annotations
import re
import time
from pathlib import Path

from darkcode.tools.base import get_ctx, tool


def _slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip()).strip("-")
    return (s or "bukti")[:80]


def _dir(ctx) -> Path:
    d = getattr(ctx, "run_dir", None)
    if d is None:
        d = ctx.root / ".darkcode" / "runs" / time.strftime("%Y%m%d-%H%M%S")
        ctx.run_dir = d
    d.mkdir(parents=True, exist_ok=True)
    return d


@tool("save_evidence", "Simpan bukti mentah (request/response/output) ke folder run.",
      {"type": "object", "properties": {
          "name": {"type": "string"}, "content": {"type": "string"}},
       "required": ["name", "content"]}, danger="write", category="report")
async def save_evidence(name: str, content: str) -> str:
    ctx = get_ctx()
    path = _dir(ctx) / f"{_slug(name)}.txt"
    path.write_text(content)
    return f"OK: bukti -> {path.relative_to(ctx.root)}"


@tool("write_report", "Tulis laporan markdown final ke root proyek.",
      {"type": "object", "properties": {
          "markdown": {"type": "string"},
          "target": {"type": "string"}},
       "required": ["markdown"]}, danger="write", category="report")
async def write_report(markdown: str, target: str = "target") -> str:
    ctx = get_ctx()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = ctx.root / f"laporan-{_slug(target)}-{stamp}.md"
    header = (f"# Laporan {target}\n\n"
              f"- Waktu: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
              f"- Root: {ctx.root}\n\n---\n\n")
    path.write_text(header + markdown)
    return f"OK: laporan -> {path.name} ({len(markdown)} byte)"
REPORT

python3 - <<'REG'
import pathlib
p = pathlib.Path("darkcode/tools/__init__.py"); s = p.read_text()
if "report" not in s:
    s = s.replace("    python_exec,", "    python_exec,\n    report,")
    p.write_text(s)
assert "report" in p.read_text(), "gagal daftarkan report"
print("tools/__init__.py OK")
REG

python3 - <<'CTX'
import pathlib
p = pathlib.Path("darkcode/agent/context.py"); s = p.read_text()
if "run_dir" not in s:
    s = s.replace("    allow: set[str] = field(default_factory=set)",
                  "    allow: set[str] = field(default_factory=set)\n    run_dir: Path | None = None")
    p.write_text(s)
assert "run_dir" in p.read_text(), "gagal tambah run_dir"
print("context.py OK")
CTX

cat > darkcode/tools/hack_recon.py <<'RECON'
from __future__ import annotations
import asyncio
import hashlib
import ssl

import httpx

from darkcode.tools.base import get_ctx, tool

UA = "Mozilla/5.0 (compatible; DarkCode/0.1)"


@tool("header_audit", "Audit header keamanan dan beri skor.",
      {"type": "object", "properties": {"url": {"type": "string"}},
       "required": ["url"]}, danger="network", category="recon")
async def header_audit(url: str) -> str:
    ctx = get_ctx()
    async with httpx.AsyncClient(follow_redirects=True, verify=ctx.cfg.verify_tls,
                                 timeout=20, headers={"User-Agent": UA}) as c:
        r = await c.get(url)
    checks = {
        "strict-transport-security": "HSTS",
        "content-security-policy": "CSP",
        "x-content-type-options": "nosniff",
        "x-frame-options": "anti-clickjacking",
        "referrer-policy": "referrer",
        "permissions-policy": "permissions",
    }
    missing = [label for h, label in checks.items() if h not in r.headers]
    leaked = [h for h in ("server", "x-powered-by", "x-aspnet-version") if h in r.headers]
    score = max(0, 100 - len(missing) * 15 - len(leaked) * 5)
    return (f"Skor: {score}/100\nHilang: {', '.join(missing) or 'tidak ada'}\n"
            f"Bocor info: {', '.join(leaked) or 'tidak ada'}")


async def _cert(host: str, port: int, strict: bool):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED if strict else ssl.CERT_NONE
    _r, w = await asyncio.wait_for(asyncio.open_connection(host, port, ssl=ctx), 12)
    try:
        info = w.get_extra_info("peercert") or {}
        der = w.get_extra_info("ssl_object").getpeercert(binary_form=True)
        proto = w.get_extra_info("ssl_object").version()
        cipher = (w.get_extra_info("ssl_object").cipher() or ["?", "?"])[0]
    finally:
        w.close()
    return info, der, proto, cipher


@tool("tls_info", "Info sertifikat TLS: subjek, SAN, issuer, masa berlaku, protokol.",
      {"type": "object", "properties": {"host": {"type": "string"},
                                        "port": {"type": "integer"}},
       "required": ["host"]}, danger="network", category="recon")
async def tls_info(host: str, port: int = 443) -> str:
    info, der, proto, cipher = {}, None, "?", "?"
    note = ""
    try:
        info, der, proto, cipher = await _cert(host, port, True)
    except Exception as exc:
        note = f"(chain tidak tervalidasi: {type(exc).__name__})\n"
        try:
            info, der, proto, cipher = await _cert(host, port, False)
        except Exception as exc2:
            return f"ERROR: {exc2}"
    lines = [
        f"Protokol: {proto}  Cipher: {cipher}",
        f"Subject : {info.get('subject')}",
        f"Issuer  : {info.get('issuer')}",
        f"Valid   : {info.get('notBefore')} .. {info.get('notAfter')}",
        f"SAN     : {[v for _, v in info.get('subjectAltName', ())]}",
    ]
    if der:
        lines.append(f"SHA256  : {hashlib.sha256(der).hexdigest()}")
    return note + "\n".join(lines)


@tool("whois", "Query whois/RDAP untuk domain atau IP.",
      {"type": "object", "properties": {"target": {"type": "string"}},
       "required": ["target"]}, danger="network", category="recon")
async def whois(target: str) -> str:
    import shutil
    if shutil.which("whois"):
        proc = await asyncio.create_subprocess_exec(
            "whois", target, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT)
        out, _ = await proc.communicate()
        return out.decode(errors="replace")[:15000]
    async with httpx.AsyncClient(timeout=25, follow_redirects=True) as c:
        r = await c.get(f"https://rdap.org/domain/{target}")
    return f"HTTP {r.status_code}\n{r.text[:15000]}"


@tool("robots", "Ambil robots.txt, sitemap, dan security.txt.",
      {"type": "object", "properties": {"base": {"type": "string"}},
       "required": ["base"]}, danger="network", category="recon")
async def robots(base: str) -> str:
    base = base.rstrip("/")
    out = []
    async with httpx.AsyncClient(timeout=20, follow_redirects=True,
                                 headers={"User-Agent": UA}) as c:
        for path in ("/robots.txt", "/sitemap.xml", "/.well-known/security.txt"):
            try:
                r = await c.get(base + path)
                if r.status_code < 400 and r.text.strip():
                    out.append(f"=== {path} ({r.status_code}) ===\n{r.text[:4000]}")
            except Exception:
                continue
    return "\n\n".join(out) or "(kosong)"
RECON

python3 - <<'AGENT'
import pathlib
p = pathlib.Path("darkcode/agent/agent.py"); s = p.read_text()
old = '''        base = getattr(cfg, "system", None) or SYSTEM
        memory = self.ctx.memory()
        self.system = f"{base}\\n\\n{memory}" if memory else base'''
new = '''        base = getattr(cfg, "system", None) or SYSTEM
        try:
            base = base.format(root=self.ctx.root, perm=self.ctx.perm,
                               run_dir=self.ctx.root / ".darkcode" / "runs")
        except (KeyError, IndexError):
            pass
        memory = self.ctx.memory()
        self.system = f"{base}\\n\\n{memory}" if memory else base'''
assert old in s, "pola system prompt tidak ketemu"
p.write_text(s.replace(old, new))
print("agent.py OK")
AGENT

python3 - <<'CLI'
import pathlib
p = pathlib.Path("darkcode/cli.py"); s = p.read_text()

s = s.replace('''    print("perintah: /reset /perm <ask|auto|readonly> /model <nama> /tools <all|lite> /exit\\n")''',
'''    print("perintah: /reset /perm <ask|auto|readonly> /model <nama> /tools <all|lite> "
          "/laporan /exit\\n")''')

s = s.replace('''            if line == "/tools lite":''',
'''            if line == "/laporan":
                print("wayangge > ", end="", flush=True)
                try:
                    await a.run(
                        "Tulis laporan lengkap dari seluruh sesi ini memakai write_report. "
                        "Format: ringkasan eksekutif, tabel temuan (severity, endpoint, bukti), "
                        "langkah reproduksi per temuan, dampak, rekomendasi perbaikan. "
                        "Sertakan path bukti dari save_evidence.")
                except KeyboardInterrupt:
                    print("\\n(dihentikan)")
                except Exception as e:
                    print(f"\\n[error] {type(e).__name__}: {e}")
                print("\\n")
                continue
            if line == "/tools lite":''')

s = s.replace('''    finally:
        await a.close()''',
'''    finally:
        import gc
        await a.close()
        gc.collect()
        await asyncio.sleep(0.05)''')
p.write_text(s)
assert "/laporan" in s and "gc.collect" in s, "patch cli gagal"
print("cli.py OK")
CLI

ln -sf "$HOME/.local/bin/wayangge" "$HOME/.local/bin/wayang" 2>/dev/null || true

"$PY" - <<'SMOKE'
import asyncio, os, pathlib, tempfile
os.environ["DARKCODE_PROVIDER"] = "fake"
from darkcode.llm import fake
fake.SCRIPT = [{"text": "ok"}]
from darkcode.cli import _config, UI
from darkcode.agent.agent import Agent
from darkcode.tools import base as tbase

async def main():
    root = pathlib.Path(tempfile.mkdtemp())
    cfg = _config(); cfg.permissions = "auto"; cfg.root = root
    a = Agent(cfg, UI(quiet=True))
    assert "{root}" not in a.system and str(root) in a.system, "prompt gagal diformat"
    ev = await tbase.execute("save_evidence", {"name": "xss/login", "content": "<script>"})
    assert "bukti" in ev, ev
    rep = await tbase.execute("write_report", {"markdown": "# isi", "target": "contoh.id"})
    assert (root / rep.split("-> ")[1].split(" (")[0]).is_file()
    assert any(p.name.startswith("laporan-contoh.id") for p in root.iterdir())
    await a.close()
    print("OK — prompt, bukti, dan laporan jalan")

asyncio.run(main())
SMOKE
echo "SELESAI"
