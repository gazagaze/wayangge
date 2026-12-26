#!/usr/bin/env bash
set -u
U=${1:?url}; L=/tmp/wy; mkdir -p "$L"
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
B=$(curl -sk -m 12 -A "$UA" -o /dev/null -w '%{http_code}' "$U")
echo "awal: $B"
[ "$B" != "403" ] && { echo "bukan 403"; exit 0; }

echo "-- coba browser"
python3 scripts/bx.py open "$U" >/dev/null 2>&1
if [ -f /tmp/wy/bx/state.json ]; then
  python3 - <<'PY'
import json, pathlib
s = json.loads(pathlib.Path("/tmp/wy/bx/state.json").read_text())
L = ["# Netscape HTTP Cookie File"]
for c in s.get("cookies", []):
    L.append("\t".join([c["domain"], "TRUE" if c["domain"].startswith(".") else "FALSE",
                        c.get("path", "/"), "TRUE" if c.get("secure") else "FALSE",
                        str(int(c.get("expires") or 0)), c["name"], c["value"]]))
pathlib.Path("/tmp/wy/jar.txt").write_text("\n".join(L) + "\n")
PY
  bash scripts/session.sh cfg >/dev/null 2>&1
  C=$(bash scripts/session.sh cfg)
  A=$(curl -sk -m 12 -K "$C" -o /dev/null -w '%{http_code}' "$U")
  echo "  cookie-browser: $A"
  [ "$A" != "403" ] && { echo "BUKA: cookie"; exit 0; }
fi

echo "-- coba impersonate"
wy evade "$U" --n 1 >/dev/null 2>&1 && echo "  evade jalan (lihat output di atas)"

for o in "--http1.0" "-A curl/8.5.0" "-A Googlebot/2.1" "-A Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)"; do
  A=$(curl -sk -m 12 $o -o /dev/null -w '%{http_code}' "$U")
  echo "  $o: $A"; [ "$A" != "403" ] && { echo "BUKA: $o"; exit 0; }
done

echo "TETAP 403 — butuh sesi manual"
exit 1
