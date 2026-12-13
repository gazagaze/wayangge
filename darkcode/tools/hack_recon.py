from __future__ import annotations

import asyncio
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
    leaked = [h for h in ("server", "x-powered-by", "x-aspnet-version")
              if h in r.headers]
    score = max(0, 100 - len(missing) * 15 - len(leaked) * 5)
    return (f"Skor: {score}/100\nHilang: {', '.join(missing) or 'tidak ada'}\n"
            f"Bocor info: {', '.join(leaked) or 'tidak ada'}")


@tool("tls_info", "Info sertifikat TLS: subjek, SAN, issuer, masa berlaku.",
      {"type": "object", "properties": {"host": {"type": "string"},
                                        "port": {"type": "integer"}},
       "required": ["host"]}, danger="network", category="recon")
async def tls_info(host: str, port: int = 443) -> str:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port, ssl=ctx), 10)
        cert = writer.get_extra_info("peercert") or {}
        der = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
        writer.close()
    except Exception as exc:
        return f"ERROR: {exc}"
    import hashlib
    lines = [f"Subject : {cert.get('subject')}", f"Issuer  : {cert.get('issuer')}",
             f"Valid   : {cert.get('notBefore')} .. {cert.get('notAfter')}",
             f"SAN     : {[v for _, v in cert.get('subjectAltName', ())]}",
             f"SHA256  : {hashlib.sha256(der).hexdigest()}"]
    return "\n".join(lines)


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