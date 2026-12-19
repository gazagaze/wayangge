#!/usr/bin/env bash
# cek kemungkinan subdomain takeover
set -u; H=${1:?host}; H=${H#https://}; H=${H%%/*}
L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"; P=$L/takeover-$(date +%H%M%S).txt
{
  echo "host: $H"; echo "cname: $(dig +short CNAME "$H")"; echo "a: $(dig +short A "$H")"
  echo "ns: $(dig +short NS "$(printf '%s' "$H" | sed -E 's/^[^.]+\.//')")"
  echo "--- body"
  curl -sk -m 15 -A 'Mozilla/5.0' "https://$H/" | head -c 500
} > "$P"
C=$(dig +short CNAME "$H")
[ -z "$C" ] && { echo "tanpa CNAME -> bukan kandidat takeover"; echo "bukti: $P"; exit 1; }
TGT=$(printf '%s' "$C" | head -1)
echo "CNAME -> $TGT"
dig +short "$TGT" | grep -q . || echo "!! target CNAME NXDOMAIN = kandidat kuat"
B=$(sed -n '/--- body/,$p' "$P")
while IFS='|' read -r fp pr claim; do
  printf '%s' "$B" | grep -qi "$fp" && { echo "PROVIDER=$pr"; echo "CLAIM: $claim"; }
done <<'X'
There isn't a GitHub Pages site here|GitHub Pages|buat repo <user>/<user>.github.io atau set custom domain di Settings>Pages
No such app|Heroku|heroku apps:create <nama> lalu heroku domains:add <host>
NoSuchBucket|S3|aws s3 mb s3://<bucket> lalu tambahkan CNAME
404 Web Site not found|Azure|buat App Service baru, daftarkan custom domain + verifikasi
Domain is not configured|Vercel|tambah domain di dashboard Vercel
project not found|Netlify|add custom domain di dashboard Netlify
X
echo "bukti: $P"
