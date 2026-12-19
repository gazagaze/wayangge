#!/usr/bin/env bash
set -Eeuo pipefail
B="$HOME/.local/bin"; mkdir -p "$B"
sudo apt-get install -y -qq unzip ruby ruby-dev build-essential libcurl4-openssl-dev >/dev/null 2>&1 || true

gh() {
  repo="$1"; pat="$2"; name="$3"
  url=$(curl -fsSL "https://api.github.com/repos/$repo/releases/latest" \
        | grep -o "\"browser_download_url\": *\"[^\"]*$pat\"" | head -1 \
        | sed 's/.*"\(https[^"]*\)".*/\1/')
  if [ -z "${url:-}" ]; then echo "  $name: asset tidak ketemu"; return 1; fi
  echo "  $name <- $url"
  curl -fsSL "$url" -o "/tmp/$name.zip"
  rm -rf "/tmp/$name.x"; mkdir -p "/tmp/$name.x"
  unzip -oq "/tmp/$name.zip" -d "/tmp/$name.x"
  f=$(find "/tmp/$name.x" -type f -name "$name" | head -1)
  [ -n "$f" ] || { echo "  $name: binary tidak ada di arsip"; return 1; }
  install -m 755 "$f" "$B/$name"
}

echo "projectdiscovery + ffuf"
gh projectdiscovery/nuclei "linux_amd64.zip" nuclei || true
gh projectdiscovery/httpx "linux_amd64.zip" httpx || true
gh projectdiscovery/subfinder "linux_amd64.zip" subfinder || true
gh ffuf/ffuf "linux_amd64.zip" ffuf || true
gh owasp-amass/amass "linux_amd64.zip" amass || true

echo "wpscan (gem)"
sudo gem install --no-document wpscan >/dev/null 2>&1 && echo "  wpscan OK" || echo "  wpscan gagal"

echo "verifikasi:"
for b in nuclei httpx subfinder ffuf amass wpscan; do
  command -v "$b" >/dev/null && echo "  ADA   $b" || echo "  TIDAK $b"
done
timeout 90 "$B/nuclei" -update-templates >/dev/null 2>&1 || true
echo "selesai"
