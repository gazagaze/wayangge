#!/usr/bin/env bash
# target.sh begin <target> [--force] | status | close [--force]
set -u
cd "$(dirname "$0")/.." || exit 1
K="$HOME/.wayangge"; RUN="$K/run"; CURF="$K/current"
mkdir -p "$RUN"

slug(){ printf '%s' "$1" | sed -E 's#https?://##; s#/.*##; s#[^a-zA-Z0-9.]#_#g'; }
active(){ cat "$CURF" 2>/dev/null; }

case "${1:-status}" in
begin)
  T="${2:?target}"; S=$(slug "$T"); A=$(active)
  if [ -n "$A" ] && [ "${3:-}" != "--force" ]; then
    echo "masih aktif: $A"; echo "tutup dulu (wy close) atau begin $T --force"; exit 1
  fi
  [ -n "$A" ] && [ "${3:-}" = "--force" ] && echo "paksa: $A ditinggal di $RUN/$A"
  D="$RUN/$S"; mkdir -p "$D/loot"
  printf '%s\n' "$S" > "$CURF"
  [ -f "$D/meta.json" ] || printf '{"target":"%s","start":"%s"}\n' "$T" "$(date -Is)" > "$D/meta.json"
  for L in /tmp/wy /tmp/delen; do rm -rf "$L" 2>/dev/null; ln -sfnT "$D" "$L" 2>/dev/null || true; done
  echo "target aktif: $T"; echo "dir: $D"; echo "TUTUP: wy close" ;;
status)
  A=$(active); [ -z "$A" ] && { echo "tidak ada target aktif"; exit 1; }
  echo "aktif: $A"; cat "$RUN/$A/meta.json" 2>/dev/null
  echo "artefak: $(find "$RUN/$A" -type f 2>/dev/null | wc -l) file di $RUN/$A" ;;
close)
  A=$(active); [ -z "$A" ] && { echo "tidak ada target aktif"; exit 1; }
  D="$RUN/$A"
  if [ "${2:-}" != "--force" ] && [ -t 0 ]; then
    read -r -p "tutup $A: laporan -> pelajaran -> hapus? [y/N] " a
    [ "${a:-n}" = y ] || exit 1
  fi
  [ -f scripts/report.sh ] && bash scripts/report.sh "$D"
  [ -f scripts/lessons.py ] && python3 scripts/lessons.py "$D"
  [ -n "$D" ] && [ "$D" != "$RUN" ] && rm -rf "$D"
  rm -rf /tmp/wy /tmp/delen; rm -f "$CURF"
  ~/wayangge/.venv/bin/python ~/wayangge/scripts/sync.py push >> ~/.wayangge/kb/sync.log 2>&1 \
    || echo "[$(date -Is)] sync push GAGAL" >> ~/.wayangge/kb/sync.log
  echo "selesai. state tetap di $K/state/$A.json" ;;
*) echo "begin <target> [--force] | status | close [--force]"; exit 2 ;;
esac
