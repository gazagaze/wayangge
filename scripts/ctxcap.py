#!/usr/bin/env python3
"""ctxcap.py <url> -> JSON ctx untuk bucket. Tanpa ini, semua target jatuh ke 'unknown'."""
import json
import re
import subprocess
import sys

u = sys.argv[1]
r = subprocess.run(["curl", "-sk", "-m", "15", "-D", "-", "-o", "/dev/null",
                    "-A", "Mozilla/5.0", u], capture_output=True, text=True, check=False).stdout.lower()
srv = ""
m = re.search(r"^server:\s*(.+)$", r, re.MULTILINE)
if m: srv = m.group(1).strip()
ctx = {}
if srv: ctx["server"] = srv
if re.search(r"cloudflare|akamai|imperva|sucuri|big-ip|aws.?waf|f5", r): ctx["waf"] = True
if re.search(r"\.aspx|__viewstate", r): ctx["tech"] = "aspnet"
if re.search(r"graphql|/gql", u): ctx["tech"] = "graphql"
print(json.dumps(ctx))
