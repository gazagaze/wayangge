#!/usr/bin/env python3
"""Latih ranker dari outcomes berperingkat."""
from __future__ import annotations
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import importlib.util as _ilu, pathlib as _pl
_spec = _ilu.spec_from_file_location(
    "_kelas", _pl.Path(__file__).resolve().parent.parent / "darkcode" / "agent" / "kelas.py")
_km = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_km)
KELAS = _km.KELAS
from darkcode.ml import ranker
# mlbridge di-skip (hindari httpx)

T2K = {}
for _k in KELAS:
    T2K[_k] = _k
    try:
        for _t in []:
            T2K.setdefault(_t, _k)
    except Exception:
        pass


O = pathlib.Path.home() / ".wayangge" / "kb" / "outcomes.jsonl"
FASE = {n: i for i, n in enumerate(("fp", "probe", "inject", "leak", "exploit", "loot"))}
BUCKET = (
    (("php", "laravel", "symfony", "codeigniter", "lamp"), "lamp"),
    (("wordpress", "drupal", "joomla", "cms"), "cms"),
    (("iis", "aspnet", "asp", "aspx", "webforms"), "iis"),
    (("azure", "b2c", "aad", "oauth", "saml", "oidc"), "idp"),
    (("angular", "react", "vue", "spa", "next"), "spa"),
    (("graphql", "gql"), "graphql"),
    (("s3", "blob", "bucket", "minio", "storage"), "storage"),
    (("nginx", "apache", "httpd"), "lamp"),
    (("cloudflare", "akamai", "imperva", "waf"), "wafed"),
    (("java", "spring", "jsp"), "java"),
    (("node", "express"), "node"),
    (("aws", "cloudfront"), "aws"),
)


# _bucket_mod di-skip (hindari darkcode.agent.__init__ -> httpx)


def _bucket(tech: str) -> str:
    t = (tech or "").lower()
    for kata, b in BUCKET:
        if any(k in t for k in kata):
            return b
    return ""


per: dict[str, dict[str, tuple[float, dict]]] = {}

for line in O.read_text(errors="ignore").splitlines()[-200000:]:
    try:
        d = json.loads(line)
    except Exception:
        continue
    _kl = T2K.get(d.get("tool") or "")
    if not _kl:
        continue
    k = KELAS[_kl]
    b = _bucket(d.get("tech") or "")
    rw = min(float(d.get("yield_") or d.get("yield") or 0), 3.0) / 3.0
    rw = 0.7 * rw + 0.3 * float(d.get("reward") or 0)
    f = {"af_tech": 1.0 if b and b in (k.get("tech") or ()) else 0.0,
         "fase_dini": 1.0 / (1 + FASE.get(k["phase"], 9)),
         "punya_verify": 1.0 if k.get("verify") else 0.0,
         "jarak_kelas": 1.0 if b == _bucket(" ".join(k.get("tech") or ())) else 0.0,
         "biaya": 0.0}
    slot = per.setdefault(d.get("tech") or "", {})
    lama = slot.get(_kl)
    if lama is None or rw > lama[0]:
        slot[_kl] = (rw, f)

pas = []
for tech, kelas in per.items():
    if len(kelas) < 2:
        continue
    baris = sorted(kelas.items(), key=lambda x: -x[1][0])
    for i in range(len(baris)):
        for j in range(i + 1, len(baris)):
            if baris[i][1][0] > baris[j][1][0]:
                pas.append((baris[i][1][1], baris[j][1][1]))
if not pas:
    sys.exit("belum ada pasangan berperingkat")
import random
random.Random(0).shuffle(pas)
potong = int(len(pas) * 0.8)
latih_set, uji_set = pas[:potong], pas[potong:]
ranker.latih(latih_set)

benar = {}
for a, c in uji_set:
    for k in a:
        if a.get(k) != c.get(k):
            benar.setdefault("_", set())
ndcg = 0.0
if uji_set:
    from darkcode.ml.ranker import ndcg as _ndcg
    b = ranker._muat()
    vals = []
    for a, c in uji_set:
        ranked = sorted([("a", a), ("c", c)], key=lambda x: -ranker.skor(b, x[1]))
        vals.append(_ndcg([nm for nm, _ in ranked], {"a"}, k=2))
    ndcg = sum(vals) / len(vals) if vals else 0.0
# evaluasi ranker vs prior di evalset/dev (kalau ada)
eval_score = None
prior_score = None
try:
    import subprocess, sys as _sys
    _root = pathlib.Path(__file__).resolve().parent.parent
    _r = subprocess.run([_sys.executable, str(pathlib.Path(__file__).with_name("eval.py")),
                         "--mode", "ranker_murni", "-n", "3"],
                        capture_output=True, text=True, timeout=120, cwd=str(_root))
    for _line in _r.stdout.splitlines():
        if _line.startswith("SKOR="):
            eval_score = float(_line.split("SKOR=")[1].split()[0])
    _r2 = subprocess.run([_sys.executable, str(pathlib.Path(__file__).with_name("eval.py")),
                          "--mode", "prior", "-n", "3"],
                         capture_output=True, text=True, timeout=120, cwd=str(_root))
    for _line in _r2.stdout.splitlines():
        if _line.startswith("SKOR="):
            prior_score = float(_line.split("SKOR=")[1].split()[0])
except Exception as _e:
    print(f"[debug] eval_score/prior_score gagal: {type(_e).__name__}: {_e}")
_meta = {"ndcg_holdout": ndcg, "n_latih": len(latih_set), "n_uji": len(uji_set)}
print(f"[debug] eval_score={eval_score} prior_score={prior_score}")
if eval_score is not None:
    _meta["eval_score"] = eval_score
if prior_score is not None:
    _meta["prior_score"] = prior_score
ranker._meta_tulis(_meta)
print(f"akurasi pasangan holdout: {ndcg:.3f}")
print("pasangan:", len(pas))
print(ranker.status())
