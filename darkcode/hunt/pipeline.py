"""Pipeline hunt: subdomain -> probe -> scan. Fallback internal bila binary absen."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from darkcode.tools import base as tbase
from darkcode.tools.ext import have


@dataclass
class Stage:
    name: str
    status: str = "pending"
    started: float = 0.0
    output: str = ""
    items: list[str] = field(default_factory=list)


@dataclass
class Report:
    target: str
    profile: str
    stages: list[Stage] = field(default_factory=list)
    ctx: dict = field(default_factory=dict)

    def render(self) -> str:
        lines = [f"# Laporan hunt: {self.target}", f"profil: {self.profile}", ""]
        for st in self.stages:
            lines.append(f"## {st.name} [{st.status}] {st.started and ''}")
            lines.append(st.output or "(kosong)")
            lines.append("")
        return "\n".join(lines)


async def _call(tool: str, **kwargs) -> str:
    return await tbase.execute(tool, kwargs)


_NUCLEI_TEMPLATES: bool | None = None


def _nuclei_has_templates() -> bool:
    """Cek sekali apakah nuclei punya template. Cache hasilnya."""
    global _NUCLEI_TEMPLATES
    if _NUCLEI_TEMPLATES is not None:
        return _NUCLEI_TEMPLATES
    import shutil
    import subprocess
    if not shutil.which("nuclei"):
        _NUCLEI_TEMPLATES = False
        return False
    try:
        r = subprocess.run(["nuclei", "-tl"], capture_output=True, text=True, timeout=15)
        _NUCLEI_TEMPLATES = bool((r.stdout or "").strip())
    except Exception:
        _NUCLEI_TEMPLATES = False
    return _NUCLEI_TEMPLATES


PROFILES = {
    "quick": {"nuclei_severity": "critical,high", "subdomain": False, "dirs": False},
    "web": {"nuclei_severity": "critical,high,medium", "subdomain": False, "dirs": True},
    "full": {"nuclei_severity": "critical,high,medium,low", "subdomain": True, "dirs": True},
}


async def run_hunt(target: str, profile: str = "quick") -> Report:
    conf = PROFILES.get(profile, PROFILES["quick"])
    report = Report(target=target, profile=profile)
    host = target.replace("https://", "").replace("http://", "").split("/")[0]
    base = target if target.startswith("http") else f"https://{host}"

    # 1. DNS
    st = Stage("dns", started=time.time())
    report.stages.append(st)
    st.output = await _call("dns_lookup", name=host)
    st.status = "ok" if not st.output.startswith("ERROR") else "gagal"

    # 2. Subdomain
    if conf["subdomain"]:
        st = Stage("subdomain", started=time.time())
        report.stages.append(st)
        if have("subfinder"):
            st.output = await _call("subfinder_enum", domain=host)
        else:
            st.output = await _call("subdomain_enum", domain=host)
        st.items = [l.split()[0] for l in st.output.splitlines() if "." in l][:200]
        st.status = "ok" if st.items else "kosong"

    # 3. Fingerprint
    st = Stage("fingerprint", started=time.time())
    report.stages.append(st)
    st.output = await _call("http_fingerprint", url=base)
    st.status = "ok"

    # 4. Header audit
    st = Stage("header_audit", started=time.time())
    report.stages.append(st)
    st.output = await _call("header_audit", url=base)
    st.status = "ok"
    _low = (st.output or "").lower()
    if any(k in _low for k in ("cloudflare", "waf", "akamai", "imperva", "sucuri")):
        report.ctx["waf"] = True
    if any(k in _low for k in ("?id=", "id=", "numeric", "integer", "param=id")):
        report.ctx["param_kind"] = "numeric"

    # 5. Direktori
    if conf["dirs"]:
        st = Stage("dirs", started=time.time())
        report.stages.append(st)
        st.output = await _call("ffuf_dir", base=base) if have("ffuf") else \
            await _call("dir_bruteforce", base=base)
        st.status = "ok"

    # 6. Nuclei
    st = Stage("nuclei", started=time.time())
    report.stages.append(st)
    if have("nuclei") and _nuclei_has_templates():
        st.output = await _call("nuclei_scan", target=base,
                                severity=conf["nuclei_severity"])
        st.status = "ok" if "temuan" in st.output else "kosong"
    else:
        st.output = await _call("sqli_probe", url=base, param="id") + "\n" + \
            await _call("cors_check", url=base)
        st.status = "fallback"

    return report

async def run_hunt_into_ctx(target: str, profile: str = "quick", ctx=None) -> Report:
    """Jalankan hunt lalu salin report.ctx ke ToolContext (kalau diberi)."""
    report = await run_hunt(target, profile)
    if ctx is not None:
        cur = dict(getattr(ctx, "ctx", {}) or {})
        cur.update(report.ctx or {})
        ctx.ctx = cur
    return report
