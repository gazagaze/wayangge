"""Reflection: extract findings, tentukan step reaktif."""
from __future__ import annotations

import re

from .planner import Step

_SUB_RE = re.compile(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+){1,})\b", re.IGNORECASE)
_URL_RE = re.compile(r"(https?://[^\s'\"<>]+)")
_VULN_RE = re.compile(r"\[critical\]|\[high\]|CVE-\d{4}-\d+", re.IGNORECASE)


def reflect(step: Step, result: str) -> dict:
    findings = {"subdomains": [], "endpoints": [], "vulns": []}
    new_steps: list[Step] = []

    for m in _SUB_RE.findall(result or ""):
        low = m.lower()
        if low in findings["subdomains"]:
            continue
        if not low.endswith((".com", ".net", ".org", ".io", ".dev", ".id", ".co", ".be", ".lu")):
            continue
        findings["subdomains"].append(low)
        new_steps.append(Step("recon", "httpx", low, {"host": low}))
        new_steps.append(Step("vuln_scan", "nuclei", low, {"url": f"https://{low}"}))

    for m in _URL_RE.findall(result or ""):
        if m in findings["endpoints"]:
            continue
        findings["endpoints"].append(m)

    if _VULN_RE.search(result or ""):
        findings["vulns"].append(result[:200])
        new_steps.append(Step("exploit", "nuclei", step.target,
                              {"url": step.target, "severity": "critical,high"}))

    return {"findings": findings, "new_steps": new_steps}
