#!/usr/bin/env python3
import datetime
import json
import pathlib
import sys

F = pathlib.Path.home() / ".wayangge" / "claims.json"
d = json.loads(F.read_text()) if F.exists() else []
F.parent.mkdir(parents=True, exist_ok=True)
c = sys.argv[1] if len(sys.argv) > 1 else "list"
if c == "add":
    tek = ""
    if "--tek" in sys.argv:
        tek = sys.argv[sys.argv.index("--tek")+1]
    d.append({"id": len(d)+1, "tek": tek, "klaim": sys.argv[2], "verdict": None, "bukti": "", "ts": datetime.datetime.now().isoformat(timespec="seconds")})
    F.write_text(json.dumps(d, indent=1)); print(f"claim#{len(d)}")
elif c == "list":
    for x in d: print(f'{x["id"]}. [{x["verdict"] or "..."}] {x["klaim"]} {x["bukti"]}')
elif c == "verdict":
    import os
    import subprocess

    i = int(sys.argv[2])
    if i < 1 or i > len(d):
        raise SystemExit(f"claim tidak ditemukan: {i}")

    verdict = sys.argv[3].upper()
    if verdict not in {"TERVERIF", "DUGUS", "GAGAL"}:
        raise SystemExit("verdict harus TERVERIF, DUGUS, atau GAGAL")

    bukti = sys.argv[4] if len(sys.argv) > 4 else ""
    cur = d[i-1].get("verdict")
    if cur == verdict:
        raise SystemExit(f"claim#{i} sudah {verdict}")
    if cur == "TERVERIF" and verdict != "TERVERIF" and "--force" not in sys.argv:
        raise SystemExit(f"transisi mundur {cur} -> {verdict}, pakai --force")

    if verdict == "TERVERIF":
        try:
            try:
                from proof_guard import validate_claim, load_proofs
            except ImportError:
                from scripts.proof_guard import validate_claim, load_proofs

            target = os.environ.get("WY_TARGET", "").strip()
            run_dir = os.environ.get("WY_T", "").strip()

            if not target and run_dir:
                meta = pathlib.Path(run_dir) / "meta.json"
                if meta.exists():
                    target = json.loads(meta.read_text()).get("target", "")

            if not target:
                current = pathlib.Path.home() / ".wayangge/current"
                if current.exists():
                    name = current.read_text().strip()
                    meta = pathlib.Path("/tmp/wy") / name / "meta.json"
                    if meta.exists():
                        target = json.loads(meta.read_text()).get("target", "")

            if not target:
                raise SystemExit("TERVERIF ditolak: target aktif tidak diketahui")

            valid, reason, proof = validate_claim(
                d[i-1], target, load_proofs()
            )
            if not valid:
                raise SystemExit("TERVERIF ditolak: " + reason)

            if proof.get("verification_status") != "verified":
                raise SystemExit(
                    "TERVERIF ditolak: proof belum memiliki verifikasi independen"
                )
            if proof.get("impact_assessed") is not True:
                raise SystemExit(
                    "TERVERIF ditolak: dampak belum dinilai secara independen"
                )
        except SystemExit:
            raise
        except Exception as exc:
            raise SystemExit(
                f"TERVERIF ditolak: validasi gagal ({type(exc).__name__})"
            )

    d[i-1]["verdict"] = verdict
    d[i-1]["bukti"] = bukti
    F.write_text(json.dumps(d, indent=1))
    print(f"claim#{i} -> {verdict}")

    if verdict == "TERVERIF" and not os.getenv("WY_FINISHING") and not os.getenv("WY_NO_AUTOFINISH"):
        subprocess.run(
            ["bash", "scripts/finish.sh", f"claim#{i} TERVERIF"],
            check=False
        )
elif c == "status":
    open_ = [x for x in d if not x["verdict"]]
    print(f"total={len(d)} terbuka={len(open_)}")
    for x in open_: print(f'  buka: {x["id"]}. {x["klaim"]}')
    sys.exit(0 if d and not open_ else 1)
