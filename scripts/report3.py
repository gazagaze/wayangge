#!/usr/bin/env python3
"""Fail-closed Recon & Attack Report."""
import datetime
import json
import pathlib
import sys

from scripts.proof_guard import load_proofs, validate_claim, severity

D = pathlib.Path(sys.argv[1])
M = json.loads((D / "meta.json").read_text()) if (D / "meta.json").exists() else {}
CLAIMS = D/"claims.json"
claims = json.loads(CLAIMS.read_text()) if CLAIMS.exists() else []
target = str(M.get("target") or "")
proofs = load_proofs(D/"proof")
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")

verified = []
suspected = [c for c in claims if c.get("verdict") == "DUGUS"]
failed = [c for c in claims if c.get("verdict") == "GAGAL"]

for claim in claims:
    if claim.get("verdict") != "TERVERIF":
        continue
    ok, reason, proof = validate_claim(claim, target, proofs)
    if (
        ok
        and proof.get("verification_status") == "verified"
        and proof.get("impact_assessed") is True
    ):
        verified.append((claim, proof))
    else:
        item = dict(claim)
        item["_guard_reason"] = (
            reason if not ok else "verifikasi independen atau penilaian dampak belum lengkap"
        )
        suspected.append(item)

def sev(proof):
    return severity(proof)

order = ["unassessed", "info", "low", "medium", "high", "critical"]
levels = [sev(p) for _, p in verified]
overall = max(levels, key=order.index) if levels else "unassessed"

print(f"# Recon & Attack Report: {target or '-'}\n")
print(f"- waktu: {stamp}")
print(f"- target: {target or '-'}")
print(f"- severity: {overall}\n")

print("## Ringkasan")
print(
    f"Target `{target or '-'}`: {len(claims)} klaim, "
    f"{len(verified)} terverifikasi, {len(failed)} gagal, "
    f"{len(suspected)} dugaan.\n"
)

print("## Temuan\n")
for i, (claim, proof) in enumerate(verified, 1):
    response = str(proof.get("response") or "-")
    print(f"### {i}. {claim.get('klaim', '(tanpa klaim)')} ({sev(proof).upper()})")
    print(f"- URL: {proof.get('url', '-')}")
    print(f"- Referensi request (URL; raw HTTP request tidak tersedia): `{proof.get('request', '-')}`")
    print(f"- Respons: `{response.splitlines()[0][:300]}`")
    note = claim.get("bukti")
    if note and note != proof.get("response"):
        print(f"- Catatan: {note}")
    print("- Status: TERVERIF\n")

print("## Yang tidak ditemukan\n")
for claim in failed + suspected:
    reason = claim.get("_guard_reason")
    suffix = f" — {reason}" if reason else ""
    print(
        f"- {claim.get('klaim', '-')} "
        f"({claim.get('verdict') or 'DUGUS'}){suffix}"
    )
if not claims:
    print("- Belum ada data klaim untuk dinilai.")
print()

print("## Hitungan severity\n")
for level in ["critical", "high", "medium", "low", "info", "unassessed"]:
    count = sum(1 for _, proof in verified if sev(proof) == level)
    print(f"- {level}: {count}")
