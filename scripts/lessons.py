#!/usr/bin/env python3
"""lessons.py <dir> — tarik tech + outcome, tulis lessons dan bandit."""
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from darkcode.ml import core

D = pathlib.Path(sys.argv[1]); K = pathlib.Path.home()/".wayangge"/"kb"; K.mkdir(parents=True, exist_ok=True)
meta = json.loads((D/"meta.json").read_text()) if (D/"meta.json").exists() else {}
target = meta.get("target", D.name)
blob = ""
for f in list(D.glob("*.txt")) + list(D.glob("loot/*")):
    try: blob += f.read_text(errors="replace")[:20000].lower()
    except OSError: pass
TECH = {"drupal":"cms","wordpress":"cms","asp.net":"iis","iis":"iis","webforms":"iis","azure":"idp",
        "b2c":"idp","aad":"idp","jira":"atlassian","angular":"spa","react":"spa","nginx":"lamp",
        "apache":"lamp","php":"lamp","s3":"storage","minio":"storage","graphql":"spa"}
tech = sorted({v for k, v in TECH.items() if k in blob}) or [core.base_bucket(target)]
ts = ",".join(tech)
log = (D/"chain.log").read_text() if (D/"chain.log").exists() else ""
M = {"git_exposure":"git","env_exposure":"env","cors":"cors","open_redirect":"redirect","xss":"xssinject","sqli":"sqli","takeover":"takeover"}
ok = [M.get(t, t) for t, _ in re.findall(r"VERIFY (\S+) (\S+)\n  -> TERVERIF", log)]
bad = [M.get(t, t) for t, _ in re.findall(r"VERIFY (\S+) (\S+)\n  -> GAGAL", log)]
for t in ok: core.record(t, ts, 0, 1, target)
for t in bad: core.record(t, ts, 1, 0, target)
with (K/"lessons.jsonl").open("a") as f:
    f.write(json.dumps({"target": target, "date": datetime.date.today().isoformat(), "tech": tech,
                        "hit": sorted(set(ok)), "dead": sorted(set(bad))})+"\n")
print(f"pelajaran: {len(ok)} hit, {len(bad)} mati, tech={tech}")
