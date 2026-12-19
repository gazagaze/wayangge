"""Baca playbooks/classes.yaml -> aturan yang cocok dengan ctx. Bukan pengganti prior."""
from __future__ import annotations

import pathlib
import re

P = pathlib.Path(__file__).resolve().parents[2] / "playbooks" / "classes.yaml"
X = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "xp.d"

IDMAP = {
    "wildcard-dns": ["hostheader", "takeover"],
    "api-surface": ["api", "swagger", "graphql", "param"],
    "rce": ["rce", "git", "env"],
    "api-authz": ["idor", "massassign", "jwtattack", "graphql", "token"],
    "auth-bypass": ["method", "hostheader", "redirect", "oauth"],
}


def rules() -> list[dict]:
    if not P.is_file():
        return []
    out, cur = [], None
    for line in P.read_text().splitlines():
        if re.match(r"^- id:", line):
            if cur:
                out.append(cur)
            cur = {"id": line.split(":", 1)[1].strip(), "when": "", "steps": [],
                   "impact": "", "stop": ""}
        elif cur is None:
            continue
        elif re.match(r"^\s+when:", line):
            cur["when"] = line.split(":", 1)[1].strip()
        elif re.match(r"^\s+impact:", line):
            cur["impact"] = line.split(":", 1)[1].strip().strip("'")
        elif re.match(r"^\s+stop:", line):
            cur["stop"] = line.split(":", 1)[1].strip().strip("'")
        elif re.match(r"^\s+- ['\"]", line):
            cur["steps"].append(line.strip()[2:].strip("'\""))
    if cur:
        out.append(cur)
    return out


def _teknik(r: dict) -> list[str]:
    have = {p.stem for p in X.glob("*.sh")} if X.is_dir() else set()
    t = set(IDMAP.get(r["id"], []))
    for s in r["steps"]:
        for tok in re.findall(r"[a-z][a-z0-9_-]{1,20}", s.lower()):
            if tok in have:
                t.add(tok)
    return sorted(t & have) if have else sorted(t)


def match(coarse: str, ctx: dict | None = None) -> list[dict]:
    ctx = ctx or {}
    sig = " ".join((coarse, str(ctx.get("lang") or ""), str(ctx.get("server") or ""),
                    f"resp{ctx.get('resp') or ''}", "waf" if ctx.get("waf") else "",
                    "auth" if ctx.get("auth") else "", str(ctx.get("param_kind") or ""))).lower()
    out = []
    for r in rules():
        w = r["when"].lower()
        if w.startswith("selalu") or any(tok in sig for tok in re.findall(r"[a-z0-9]{3,}", w)):
            out.append({"id": r["id"], "impact": r["impact"], "stop": r["stop"],
                        "teknik": _teknik(r)})
    for r in out:
        if r["id"] in ("scope-gate", "wildcard-dns"):
            r["teknik"] = [t for t in r["teknik"] if t not in ("waf",)]
    return [r for r in out if r["teknik"] or r["impact"]]
