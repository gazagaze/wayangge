#!/usr/bin/env bash
set -u
export WY_NO_AUTOFINISH=1
S=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd); cd "$S" || exit 1
T=""; MAX=16; KEEP=""
while [ $# -gt 0 ]; do
  case "$1" in
    --timeout) BUDGET=$2; shift 2 ;;
    --max) MAX=$2; shift 2 ;;
    --keep) KEEP=$2; shift 2 ;;
    -*) shift ;;
    *) [ -z "$T" ] && T=$1; shift ;;
  esac
done
T=${T:?target}
BUDGET=${BUDGET:-${WY_BUDGET:-1200}}
START=$SECONDS
U=$(printf '%s' "$T" | sed -E 's#^([a-z]+://)?#\1#')
case "$U" in http*) ;; *)
  U="https://$T"
  C=$(curl -sk -g -m 10 -o /dev/null -w '%{http_code}' -A 'Mozilla/5.0' "$U" 2>/dev/null)
  C=${C:-000}
  case "$C" in 000|00) U="http://$T" ;; esac
 ;; esac
H=$(printf '%s' "$U" | sed -E 's#https?://##; s#/.*##')
L=${WY_LOOT:-/tmp/wy/loot}; mkdir -p "$L"; LOG=$L/hack-$(date +%H%M%S).log
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
MARK='VERIFIED|RENTAN|PROVIDER=|NXDOMAIN|LFI |SSRF |SSTI |CRLF |RCE |EXEC|DIALOG|Set-Cookie:ota'
eval_yield(){
  case "$1" in
    method|api|idor|param)
      [ "$(printf '%s' "$2" | grep -oE '[0-9]{3}/' | sort -u | wc -l)" -ge 2 ] && { echo "$3"; return; }; echo 0 ;;
    *) printf '%s' "$2" | grep -qE "$MARK" && echo "$3" || echo 0 ;;
  esac
}
say(){ if [ "${WY_VERBOSE:-0}" = 1 ]; then echo "[$(date +%T)] $*"; fi; echo "[$(date +%T)] $*" >> "$LOG"; }

say "target $U"
if ! bash scripts/alive.sh "$U" ${WY_ALIVE_WAIT:-20} >/dev/null 2>&1; then
  say "target TIDAK SEHAT (5xx/000 x3) — berhenti, tidak buang budget"
  python3 scripts/claim.py add "target tidak sehat: 5xx/000 berulang" >/dev/null 2>&1
  CID=$(python3 scripts/claim.py list 2>/dev/null | tail -1 | cut -d. -f1)
  python3 scripts/claim.py verdict "$CID" GAGAL "target 5xx" >/dev/null 2>&1
  wy finish "target down"; exit 2
fi
CTX=$(python3 scripts/ctxcap.py "$U" 2>/dev/null || echo '{}')
bash scripts/session.sh init "$U" >/dev/null 2>&1
say "ctx $CTX"
PROFILE=$(bash scripts/profile.sh "$U" 2>/dev/null || echo generic)
if ! bash scripts/gate.sh "$U" 2>&1 | tail -8; then
  say "tempo: tembok 403 tidak tembus"
  python3 scripts/claim.py add "tembok 403 tidak tembus" --tek api >/dev/null 2>&1
  CID=$(python3 scripts/claim.py list 2>/dev/null | tail -1 | cut -d. -f1)
  python3 scripts/claim.py verdict "$CID" GAGAL "403 wall" >/dev/null 2>&1
  wy finish "403 wall"; exit 3
fi
say "profil: $PROFILE"
[ "$PROFILE" = down ] && { say "target down"; wy finish "target down"; exit 2; }
TECH=$(python3 - "$CTX" "$H" <<'PY'
import json, sys
d = json.loads(sys.argv[1] or "{}")
srv = (d.get("server") or "").lower()
tech = d.get("tech") or ""
if not tech:
    tech = ("iis" if "iis" in srv or "microsoft" in srv else
            "lamp" if "nginx" in srv or "apache" in srv else "")
if d.get("waf"): tech = (tech + ",wafed") if tech else "wafed"
print(tech or sys.argv[2])
PY
)
say "tech $TECH"

BASE=$(curl -sk -g -m 15 -A "$UA" -o /dev/null -w '%{size_download}' "$U" || echo 0)
PU=""
for p in id q search page file cat cmd url path name; do
  S2=$(curl -sk -g -m 12 -A "$UA" -o /dev/null -w '%{size_download}' "$U?$p=1" 2>/dev/null || echo "$BASE")
  if [ "${S2:-0}" != "$BASE" ]; then PU="$U?$p=FUZZ"; say "param: $p ($S2 vs $BASE)"; break; fi
done
[ -z "$PU" ] && { PU="$U?FUZZ=1"; say "param: tidak ada beda, pakai FUZZ=1"; }

FIELD=$(curl -sk -g -m 12 -A "$UA" "$U" \
  | grep -oE '<(input|select|textarea)[^>]*name="[^"]+"' \
  | grep -oE 'name="[^"]+"' \
  | grep -viE 'viewstate|eventvalidation|generator|__event|button|submit|csrf|token' \
  | head -1 | sed 's/name="//; s/"$//')
[ -n "$FIELD" ] && say "field form: $FIELD (mode POST)"

HITS=0; N=0; DEAD=0
PACK=$(python3 -c 'import json,sys;d=json.load(open("darkcode/profiles/"+sys.argv[1]+".json"));print("\n".join(d["m"]))' "$PROFILE" 2>/dev/null)
RANKED=$(python3 - "$PACK" "$TECH" "$MAX" <<'PY2'
import sys, subprocess
pack = [t for t in sys.argv[1].split() if t]
mx = int(sys.argv[3] or 16)
order = subprocess.run(["python3", "scripts/ml.py", "rank", sys.argv[2], "40"],
                       capture_output=True, text=True).stdout.split()
extra = [t for t in order if t not in pack]
print("\n".join((pack + extra)[:max(mx, len(pack))]))
PY2
)
for tek in $RANKED; do
  N=$((N+1)); [ "$N" -gt "${MAX:-99}" ] && break
  if [ $((SECONDS-START)) -gt "${BUDGET:-600}" ]; then say "budget ${BUDGET}s lewat"; wy finish "budget"; exit 0; fi
  case "$tek" in
    xssinject|sqli|lfi|ssti|ssrf|crlf|param|xxe) ARG="$PU" ;;
    *) ARG="$U" ;;
  esac
  say "== $tek"
  if [ -n "$FIELD" ]; then OUT=$(timeout 120 wy xp "$tek" "$U" "$FIELD" 2>&1 | head -c 4000)
  else OUT=$(timeout 120 wy xp "$tek" "$ARG" 2>&1 | head -c 4000); fi
  printf '%s\n' "$OUT" >> "$LOG"
  Y=$(python3 - "$OUT" <<'PY'
import json, re, sys
m = re.search(r'"yield":\s*(\d+)', sys.argv[1])
print(m.group(1) if m else 0)
PY
)
  Y=$(eval_yield "$tek" "$OUT" "$Y")
  printf 'VERIFY %s %s\n  -> %s\n' "$tek" "$ARG" "$(if [ "${Y:-0}" -gt 0 ]; then echo TERVERIF; else echo GAGAL; fi)" >> "${WY_T:-/tmp/wy}/chain.log"
  case "$OUT" in
    *" 502"*|*" 503"*|*" 000"*|*"Bad Gateway"*) DEAD=$((DEAD+1)) ;;
    *) DEAD=0 ;;
  esac
  if printf '%s' "$OUT" | grep -q ' 429'; then
    RA=$(printf '%s' "$OUT" | grep -oiE 'retry-after: *[0-9]+' | grep -oE '[0-9]+' | head -1)
    RA=${RA:-15}; [ "$RA" -gt 30 ] && RA=30
    say "   429 — tidur ${RA}s"; sleep "$RA"
  fi
  say "   yield=$Y$( [ "$DEAD" -ge 3 ] && echo " [5xx x$DEAD]" )"
  if [ "$DEAD" -ge 3 ]; then say "3 teknik 5xx beruntun — stop"; break; fi
  if [ "${Y:-0}" -gt 0 ]; then
    HITS=$((HITS+1)); HIT_FILE="$L/hit-$tek-$(date +%H%M%S).json"; printf '%s\n' "$OUT" > "$HIT_FILE"
    case "$tek" in
      takeover|blob) ;;
      *) V=0; RC=1
         for i in 1 2; do timeout 60 wy verify "$tek" "$ARG" >>"$LOG" 2>&1; RC=$?
           [ "$RC" = 0 ] && { V=1; break; }; done
         [ "$RC" = 2 ] && [ "$V" = 0 ] && V=2
         if [ "$V" = 1 ]; then
           if PR=$(python3 scripts/proof.py "$tek" "$ARG" "$HIT_FILE" 2>&1); then
             say "   bukti tersimpan, status UNASSESSED: $PR"
           else
             say "   proof.py gagal (exit non-zero): $PR"
           fi
           V=0
           python3 scripts/claim.py add "$tek @ $ARG" --tek "$tek" >/dev/null 2>&1
           CID=$(python3 scripts/claim.py list 2>/dev/null | tail -1 | cut -d. -f1)
           python3 scripts/claim.py verdict "$CID" "$([ "$V" = 1 ] && echo TERVERIF || echo DUGUS)" "$HIT_FILE" >/dev/null 2>&1
           [ "$V" = 1 ] && say "temuan tercatat: $tek (laporan ditulis di akhir)"
         else say "   dugaan (verify gagal)"; fi ;;
    esac
  fi
done
say "selesai: $HITS hit / $N teknik"
echo "hack: $HITS hit / $N teknik | log: $LOG"
grep -c '"yield": [1-9]' "$LOG" 2>/dev/null || true
[ "${WY_NOFIN:-0}" = 1 ] || wy finish "hack selesai"
