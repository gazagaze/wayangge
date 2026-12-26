#!/usr/bin/env bash
set -u

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)" || exit 1
ROOT="$(dirname "$SCRIPT_DIR")"
cd "$ROOT" || exit 1

[ "${WY_FINISHING:-0}" = 1 ] && exit 0
export WY_FINISHING=1

RSN=${1:-manual}
K="$HOME/.wayangge"
RUN="$K/run"

# Kunci state sebelum membaca pointer atau menyalin bukti.
command -v flock >/dev/null 2>&1 || {
  echo "GAGAL: flock tidak tersedia"
  exit 1
}
LOCK="$K/target.lock"
[ -d "$K" ] && [ ! -L "$K" ] && [ ! -L "$LOCK" ] || {
  echo "GAGAL: direktori state atau lock tidak valid"
  exit 1
}
umask 077
exec 9>>"$LOCK" || {
  echo "GAGAL: tidak bisa membuka lock"
  exit 1
}
[ -f "$LOCK" ] && [ ! -L "$LOCK" ] || {
  echo "GAGAL: lock file tidak valid"
  exit 1
}
flock -x 9 || {
  echo "GAGAL: tidak bisa memperoleh lock"
  exit 1
}
export WY_LOCK_HELD=1

A=$(cat "$K/current" 2>/dev/null || true)

[ -n "$A" ] || { echo "GAGAL: tidak ada target aktif"; exit 1; }
case "$A" in */*|.|..) echo "GAGAL: nama run tidak valid"; exit 1 ;; esac

D="$RUN/$A"
[ -d "$D" ] && [ ! -L "$D" ] || {
  echo "GAGAL: direktori run tidak valid"
  exit 1
}

T=${WY_T:-/tmp/wy/$A}

# Stage bukti sebelum close agar ikut masuk arsip.
for sub in proof loot; do
  [ ! -L "$D/$sub" ] || {
    echo "GAGAL: direktori $sub merupakan symlink"
    exit 1
  }
  mkdir -p "$D/$sub" || exit 1
done

for pair in "/tmp/wy/proof:$D/proof" "/tmp/wy/loot:$D/loot"; do
  SRC=${pair%%:*}
  DST=${pair#*:}
  if [ -d "$SRC" ] && [ ! -L "$SRC" ]; then
    while IFS= read -r -d '' file; do
      cp -p -- "$file" "$DST/" || {
        echo "GAGAL: tidak bisa menyalin bukti: $file"
        exit 1
      }
    done < <(find "$SRC" -maxdepth 1 -type f -print0)
  fi
done

if [ -d "$T" ] && [ ! -L "$T" ]; then
  while IFS= read -r -d '' file; do
    cp -p -- "$file" "$D/loot/" || {
      echo "GAGAL: tidak bisa menyalin artefak: $file"
      exit 1
    }
  done < <(find "$T" -maxdepth 1 -type f -name 'hit-*.json' -print0)
fi

# Close wajib berhasil. Jangan menyembunyikan error.
LOG=$(mktemp "${TMPDIR:-/tmp}/wy-finish.XXXXXX") || exit 1
if ! bash "$SCRIPT_DIR/target.sh" close --force >"$LOG" 2>&1; then
  cat "$LOG"
  rm -f -- "$LOG"
  echo "GAGAL: proses close tidak berhasil; finish dihentikan"
  exit 1
fi

cat "$LOG"
REP=$(sed -n 's/^laporan: \([^ ]*\).*/\1/p' "$LOG" | tail -1)
rm -f -- "$LOG"

if [ -n "$REP" ] && [ -f "$REP" ]; then
  mkdir -p /tmp/wy/laporan || exit 1
  cp -p -- "$REP" /tmp/wy/laporan/ || exit 1
  printf '%s\t%s\t%s\n' "$(date -Is)" "$T" "$REP" \
    >> /tmp/wy/laporan/index.tsv || exit 1

  V=$(sed -n 's/^| Temuan terverifikasi | \([0-9]*\) |$/\1/p' "$REP" 2>/dev/null | head -1)
  V=${V:-0}

  command -v notify-send >/dev/null && \
    notify-send "wayangge selesai ($RSN)" "$V temuan" 2>/dev/null || true
  command -v clip.exe >/dev/null && \
    printf '%s' "$REP" | clip.exe 2>/dev/null || true

  if [ -n "${WY_REPORT_HOOK:-}" ]; then
    sh -c "$WY_REPORT_HOOK '$REP'" 2>/dev/null || \
      echo "PERINGATAN: report hook gagal"
  fi

  echo "SELESAI ($RSN) — $V temuan"
  echo "$REP"
else
  echo "PERINGATAN: close berhasil tetapi file laporan tidak ditemukan"
  exit 1
fi
