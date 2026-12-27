#!/usr/bin/env python3
"""Shared fail-closed proof linkage checks. No network access."""
import datetime
import json
import pathlib
import re
from urllib.parse import urlparse

PROOF_DIR = pathlib.Path("/tmp/wy/proof")
CLAIMS_FILE = pathlib.Path("/tmp/wy/claims.json")


def _parse_ts(value):
    try:
        return datetime.datetime.fromisoformat(
            str(value).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None


def _older_than(ts, ref, toleransi=1800):
    a, b = _parse_ts(ts), _parse_ts(ref)
    return a is not None and b is not None and a < b - toleransi


def technique(claim):
    value = claim.get("tek") or (str(claim.get("klaim") or "").split() or [""])[0]
    return str(value).strip().lower()


def host(value):
    value = str(value or "").strip()
    if not value:
        return ""
    parsed = urlparse(value if "://" in value else "//" + value)
    result = (parsed.hostname or "").lower().rstrip(".")
    return result


def _root_domain(h: str) -> str:
    parts = (h or "").lower().rstrip(".").split(".")
    if len(parts) < 2:
        return h or ""
    if len(parts[-1]) == 2 and len(parts) >= 3 and parts[-2] in ("co", "com", "net", "org", "ac", "gov", "sch", "mil", "edu"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def in_scope(proof_url, target):
    ph, th = host(proof_url), host(target)
    if not (ph and th):
        return False
    if ph == th or ph.endswith("." + th):
        return True
    return _root_domain(ph) == _root_domain(th)


def load_proofs(directory=PROOF_DIR):
    result = []
    if not directory.is_dir():
        return result
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            tek = str(data.get("tek") or "").strip().lower()
            url = str(data.get("url") or "").strip()
            response = str(data.get("response") or "").strip()
            if not tek or not url or not response:
                continue
            if response in {"-", "?", "lihat chain.log"}:
                continue
            result.append(data)
        except (OSError, ValueError, TypeError):
            continue
    return result


def matching_proof(claim, target, proofs=None):
    tek = technique(claim)
    if not tek:
        return None
    proofs = load_proofs() if proofs is None else proofs
    claim_text = str(claim.get("klaim") or "")
    mentioned_hosts = re.findall(
        r"(?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,}",
        claim_text.lower()
    )
    # normalisasi: tambahkan https:// jika tidak ada scheme, agar host() bisa parse
    mentioned_hosts = [
        h if h.startswith(("http://", "https://")) else f"https://{h}"
        for h in mentioned_hosts
    ]
    claim_ts = str(claim.get("ts") or "")
    cands = []
    for proof in proofs:
        if str(proof.get("tek") or "").strip().lower() != tek:
            continue
        url = str(proof.get("url") or "")
        if not in_scope(url, target):
            continue
        if mentioned_hosts and not any(
            host(url) == host(item) for item in mentioned_hosts
        ):
            continue
        ts = str(proof.get("ts") or "")
        if claim_ts and ts and _older_than(ts, claim_ts):
            continue
        if proof.get("verification_status") != "verified":
            continue
        if int(proof.get("confirmations") or 0) < 2:
            continue
        cands.append((ts, proof))
    if not cands:
        return None
    cands.sort(key=lambda kv: kv[0], reverse=True)
    return cands[0][1]


def validate_claim(claim, target, proofs=None):
    if not isinstance(claim, dict):
        return False, "format klaim tidak valid", None
    if not technique(claim):
        return False, "teknik tidak ditentukan", None
    proof = matching_proof(claim, target, proofs)
    if proof is None:
        return False, "proof cocok untuk teknik dan target tidak ditemukan", None
    response = str(proof.get("response") or "").strip()
    if len(response) < 8:
        return False, "isi proof terlalu pendek", None
    return True, "proof cocok secara teknik dan target", proof


def severity(proof):
    """Severity is unassessed unless independently impact-assessed."""
    if not isinstance(proof, dict):
        return "unassessed"
    value = str(proof.get("severity") or "").lower()
    if proof.get("impact_assessed") is not True:
        return "unassessed"
    if value not in {"info", "low", "medium", "high", "critical"}:
        return "unassessed"
    return value
