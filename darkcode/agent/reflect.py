"""Reflection: extract findings, tentukan step reaktif."""
from __future__ import annotations

import re

from .planner import Step

_SUB_RE = re.compile(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+){1,})\b", re.IGNORECASE)
_URL_RE = re.compile(r"(https?://[^\s'\"<>]+)")
_VULN_RE = re.compile(r"\[critical\]|\[high\]|CVE-\d{4}-\d+", re.IGNORECASE)
_PATH_RE = re.compile(r"\b(\d{3})\s+\d+b?\s+(/[\w./-]+)", re.MULTILINE)
_HEADER_MISS_RE = re.compile(r"Hilang:\s*(.+)", re.IGNORECASE)
_METHOD_RE = re.compile(r"^(GET|POST|PUT|DELETE|PATCH|OPTIONS|TRACE|HEAD)\s+(\d{3})", re.MULTILINE)


def reflect(step: Step, result: str) -> dict:
    findings = {"subdomains": [], "endpoints": [], "vulns": []}
    new_steps: list[Step] = []

    # subdomain
    # host target — untuk filter false positive
    _tgt = (step.target or "").lower()
    _tgt_host = _tgt.replace("https://", "").replace("http://", "").split("/")[0]
    _tgt_root = ".".join(_tgt_host.split(".")[-2:]) if "." in _tgt_host else _tgt_host

    MAX_SUBDOMAINS = 30
    for m in _SUB_RE.findall(result or ""):
        if len(findings["subdomains"]) >= MAX_SUBDOMAINS:
            break
        low = m.lower()
        if low in findings["subdomains"]:
            continue
        if not low.endswith((".com", ".net", ".org", ".io", ".dev", ".id", ".co", ".be", ".lu")):
            continue
        # filter: hanya subdomain yang mengandung root target
        if _tgt_root and _tgt_root not in low:
            continue
        findings["subdomains"].append(low)
        new_steps.append(Step("recon", "httpx", low, {"host": low}))
        new_steps.append(Step("vuln_scan", "nuclei", low, {"url": f"https://{low}"}))

    # endpoint (full URL)
    for m in _URL_RE.findall(result or ""):
        if m in findings["endpoints"]:
            continue
        findings["endpoints"].append(m)

    # path dari dir_bruteforce: "200 44b /media" -> endpoint
    for code, path in _PATH_RE.findall(result or ""):
        if path.startswith("http"):
            full = path
        elif step.target.startswith(("http://", "https://")):
            full = step.target.rstrip("/") + path
        else:
            full = f"https://{step.target}{path}"
        if full not in findings["endpoints"]:
            findings["endpoints"].append(full)
            if code in ("200", "201", "204", "301", "302", "401", "403"):
                new_steps.append(Step("enum", "header_audit", full, {"url": full}))
                new_steps.append(Step("vuln_scan", "nuclei", full, {"url": full}))

    # method: GET 200, POST 404
    for method, code in _METHOD_RE.findall(result or ""):
        if code in ("200", "201", "204", "301", "302", "401", "403"):
            findings["endpoints"].append(f"{method} {step.target} -> {code}")

    # header hilang -> vuln low
    m = _HEADER_MISS_RE.search(result or "")
    if m:
        findings["vulns"].append(f"header hilang: {m.group(1)[:80]}")

    if _VULN_RE.search(result or ""):
        findings["vulns"].append(result[:200])
        new_steps.append(Step("exploit", "nuclei", step.target,
                              {"url": step.target, "severity": "critical,high"}))

    return {"findings": findings, "new_steps": new_steps}
