#!/usr/bin/env python3
"""report2.py <dir> — laporan lengkap. Hanya temuan ber-bukti masuk bagian temuan."""
import datetime
import json
import pathlib
import re
import sys

D = pathlib.Path(sys.argv[1]); P = D/"proof"
M = json.loads((D/"meta.json").read_text()) if (D/"meta.json").exists() else {}
CJ = D/"claims.json"
C = json.loads(CJ.read_text()) if CJ.exists() else []
from scripts.proof_guard import load_proofs, validate_claim, severity

proof_list = load_proofs(D/"proof")
ver = []
dug = [c for c in C if c.get("verdict") == "DUGUS"]
bad = [c for c in C if c.get("verdict") == "GAGAL"]

target = str(M.get("target") or "")
for c in C:
    if c.get("verdict") != "TERVERIF":
        continue
    ok, reason, proof = validate_claim(c, target, proof_list)
    if ok and proof.get("verification_status") == "verified" and proof.get("impact_assessed") is True:
        ver.append((c, proof))
    else:
        item = dict(c)
        item["_guard_reason"] = reason if not ok else "verifikasi independen atau penilaian dampak belum lengkap"
        dug.append(item)

LOG = (D/"chain.log").read_text() if (D/"chain.log").exists() else ""
TS = re.findall(r"\[(\d\d:\d\d:\d\d)\] (\S+)", LOG)

def mask(t):
    for a, b in ((r"(eyJ[\w-]{8})[\w.-]+", r"\1…"), (r"((?:AKIA|ghp_|sk_live_)[\w]{4})[\w]+", r"\1…"),
                 (r"((?i:pass|secret|token)\w*\s*[=:]\s*)\S{8,}", r"\1<redacted>")):
        t = re.sub(a, b, t)
    return t

print(f"# Laporan Uji Keamanan — {M.get('target', D.name)}\n")
print("## 1. Data uji\n")
print("| | |\n|---|---|")
print(f"| Target | `{M.get('target', '-')}` |")
print(f"| Mulai | {M.get('start', '-')} |")
print(f"| Selesai | {datetime.datetime.now().isoformat(timespec='seconds')} |")
print(f"| Temuan terverifikasi | {len(ver)} |")
print(f"| Diuji, gagal | {len(bad)} |")
print(f"| Dugaan | {len(dug)} |\n")
print("Lingkup: satu host target beserta endpoint yang ditemukan dari bundle/path-nya. Di luar itu tidak diuji.\n")

print("## 2. Ringkasan\n")
if ver:
    for c, pr in ver:
        print(f"- **[{severity(pr)}]** {c.get('klaim', '-')}")
else:
    print("Tidak ada temuan yang lolos gerbang bukti.\n")
print()

print("## 3. Metode\n")
print("Metode dan aktivitas mengikuti catatan chain.log. Status temuan ditentukan oleh kecocokan teknik, target, dan metadata verifikasi proof.\n")
print("Teknik yang dijalankan:\n")
for t in sorted({m for m in re.findall(r"== (\S+)", LOG)}):
    print(f"- `{t}`")
print("\nAlat: curl, chrome/playwright, ffuf, dalfox, sqlmap, nuclei (bila relevan).\n")

print("## 4. Temuan\n")
if not C:
    print("_Belum ada data klaim untuk dinilai._\n")
elif not ver:
    print("_Tidak ada._\n")
for i, (c, pr) in enumerate(ver, 1):
    sev = severity(pr)
    response = str(pr.get("response") or "-")
    print(f"### 4.{i} [{sev}] {c.get('klaim', '-') }\n")
    print(f"- waktu: {pr.get('ts', c.get('ts', '-'))}")
    print(f"- URL: {pr.get('url', '-')}")
    print("- status: TERVERIFIKASI\n")
    print("**Referensi request (URL tercatat, bukan raw HTTP request)**\n")
    print("```text\n" + mask(str(pr.get("request") or pr.get("url") or "-")) + "\n```\n")
    print("**Respons tercatat**\n")
    print("```\n" + mask(response[:1800]) + "\n```\n")
    print("**Dampak**\n")
    print("Metadata dampak telah ditandai dinilai; validitas dan cakupan dampak tetap perlu ditinjau dari bukti respons.\n")
    print("**Reproduksi**\n")
    print("Perintah reproduksi HTTP lengkap tidak tersedia pada record proof ini.\n")
    print(f"**Artefak mentah:** `{pr.get('raw', '-')}`\n")

print("## 5. Diuji, tidak lolos\n")
for c in bad:
    print(f"- #{c.get('id', '-')} {c.get('klaim', '-')}")
if not C: print("- Belum ada data klaim untuk dinilai.")
elif not bad: print("- (tidak ada)")
print()

print("## 6. Dugaan\n")
for c in dug:
    reason = c.get("_guard_reason", "")
    suffix = f" — {reason}" if reason else ""
    print(f"- #{c.get('id', '-')} {c.get('klaim', '-')} {suffix}")
if not C: print("- Belum ada data klaim untuk dinilai.")
elif not dug: print("- (tidak ada)")
print()

print("## 7. Kronologi\n")
for ts, s in TS[:40]:
    print(f"- {ts} `{s}`")
print()

print("## 8. Artefak\n")
for f in sorted((D/"loot").glob("*"))[:50] if (D/"loot").exists() else []:
    print(f"- `{f.name}` ({f.stat().st_size} B)")
print()

print("## 9. Batasan\n")
print("- Status autentikasi dan cakupan pengujian mengikuti catatan sesi; laporan ini tidak menyimpulkan pengujian tanpa akun.")
print("- Temuan tanpa bukti tidak dinaikkan menjadi temuan; yang lemah masuk bagian 6.")
print("- Severity tetap unassessed kecuali penilaian dampak dan tingkat severity tercatat secara eksplisit.")
