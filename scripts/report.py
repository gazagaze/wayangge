#!/usr/bin/env python3
"""report.py <dir> — laporan: target, metode, bukti, PoC, dampak, reproduksi."""
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.proof_guard import load_proofs, validate_claim

D = pathlib.Path(sys.argv[1])
M = json.loads((D/"meta.json").read_text()) if (D/"meta.json").exists() else {}
C = json.loads((D/"claims.json").read_text()) if (D/"claims.json").exists() else []
LOG = (D/"chain.log").read_text() if (D/"chain.log").exists() else ""


def mask(t):
    for p, r in ((r"(eyJ[\w-]{8})[\w.-]+", r"\1…"), (r"(AIza[\w-]{6})[\w-]+", r"\1…"),
                 (r"((?:AKIA|ghp_|sk_live_)[\w]{4})[\w]+", r"\1…")):
        t = re.sub(p, r, t)
    return t


target = str(M.get("target") or "")
proofs = load_proofs(D/"proof")
ver = []
dug = []
bad = []

for claim in C:
    if claim.get("verdict") in {"DUGUS", "GAGAL"}:
        try:
            scoped, _, _ = validate_claim(claim, target, proofs)
            if scoped:
                (dug if claim["verdict"] == "DUGUS" else bad).append(claim)
        except Exception:
            pass

for claim in C:
    if claim.get("verdict") != "TERVERIF":
        continue
    try:
        ok, reason, proof = validate_claim(claim, target, proofs)
        if ok and proof.get("verification_status") == "verified" and proof.get("impact_assessed") is True:
            ver.append((claim, proof))
        else:
            item = dict(claim)
            item["_guard_reason"] = reason if not ok else "verifikasi independen atau penilaian dampak belum lengkap"
            dug.append(item)
    except Exception as exc:
        item = dict(claim)
        item["_guard_reason"] = "validasi gagal: " + type(exc).__name__
        dug.append(item)

print("# Laporan Uji Keamanan\n")
print("| | |\n|---|---|")
print(f"| Target | `{M.get('target', D.name)}` |")
print(f"| Mulai | {M.get('start', '-')} |")
print(f"| Selesai | {datetime.datetime.now().isoformat(timespec='seconds')} |")
print(f"| Temuan terverifikasi | {len(ver)} |\n")

print("## Ringkasan\n")
if not ver:
    print("Tidak ada temuan terverifikasi. Yang diuji dan gagal ada di lampiran.\n")
for c, _proof in ver:
    print(f"- **#{c['id']}** {c['klaim']}")
print()

print("## Metode\n")
print("Metode mengikuti aktivitas yang tercatat pada chain.log dan proof yang lolos validasi.")
print("Laporan tidak menjalankan PoC atau menganggap hasil scanner sebagai verifikasi independen.\n")
for t in sorted({m for m in re.findall(r"VERIFY (\S+)", LOG)}):
    print(f"- `{t}`")
print()

for c, proof in ver:
    n = c["id"]
    print(f"## Temuan #{n} — {c['klaim']}\n")
    print(f"**Status:** TERVERIFIKASI  \n**Waktu:** {c.get('ts', '-')}\n")
    print("### Bukti\n")
    print("```json")
    print(mask(json.dumps(proof, ensure_ascii=False, indent=2)[:1800]))
    print("```\n")
    print("### PoC\n")
    print("_PoC tidak dibuat atau dijalankan otomatis oleh generator laporan._\n")
    print("### Dampak\n")
    print("Dampak telah melewati gerbang penilaian independen.\n")
    print("### Reproduksi\n")
    print("_Reproduksi tidak dijalankan otomatis saat membuat laporan._\n")

print("## Lampiran — diuji, tidak lolos\n")
for c in bad + dug:
    print(f"- [{c.get('verdict')}] #{c['id']} {c['klaim']}")
print()
print("## Artefak\n")
for f in sorted((D/"loot").glob("*"))[:40] if (D/"loot").exists() else []:
    print(f"- `{f.name}` ({f.stat().st_size} B)")
