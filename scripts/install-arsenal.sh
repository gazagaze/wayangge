#!/usr/bin/env bash
set -uo pipefail
B="$HOME/.local/bin"; mkdir -p "$B"
export GOBIN="$B"
export PATH="$B:$HOME/go/bin:$PATH"
TMP=$(mktemp -d)
OK=(); FAIL=()

apt() { sudo apt-get install -y -qq "$@" >/dev/null 2>&1; }
try() { local n="$1"; shift; if "$@" >/dev/null 2>&1; then OK+=("$n"); echo "  OK    $n"; else FAIL+=("$n"); echo "  GAGAL $n"; fi; }

gh() {
  local repo="$1" name="$2"
  local url f
  url=$(curl -fsSL "https://api.github.com/repos/$repo/releases/latest" \
        | grep -o "\"browser_download_url\": *\"[^\"]*linux_amd64[^\"]*\"" | head -1 \
        | sed 's/.*"\(https[^"]*\)".*/\1/')
  [ -n "${url:-}" ] || return 1
  f="$TMP/$(basename "$url")"
  curl -fsSL "$url" -o "$f" || return 1
  rm -rf "$TMP/x"; mkdir -p "$TMP/x"
  case "$f" in
    *.zip) unzip -oq "$f" -d "$TMP/x" || return 1 ;;
    *.tar.gz|*.tgz) tar -xzf "$f" -C "$TMP/x" || return 1 ;;
    *) cp "$f" "$TMP/x/$name" ;;
  esac
  local bin
  bin=$(find "$TMP/x" -type f -name "$name" | head -1)
  [ -n "$bin" ] || return 1
  install -m 755 "$bin" "$B/$name"
}

echo "=== [1] prasyarat"
apt unzip tar curl golang-go ruby ruby-dev build-essential libcurl4-openssl-dev \
    python3-pip python3-venv postgresql libpq-dev
echo "  go: $(go version 2>/dev/null || echo tidak ada)"

echo "=== [2] fix ffuf + amass"
try ffuf gh ffuf/ffuf ffuf
try amass gh owasp-amass/amass amass

echo "=== [3] apt: recon & scanning"
for p in nmap masscan sqlmap nikto gobuster dirb whatweb sslscan \
         dnsutils dnsrecon dnsenum fierce whois traceroute; do try "$p" apt "$p"; done

echo "=== [4] apt: credential & wireless"
for p in hydra medusa ncrack john hashcat crunch cewl exploitdb; do try "$p" apt "$p"; done
for p in aircrack-ng reaver wifite; do try "$p" apt "$p"; done

echo "=== [5] apt: SMB / AD / snmp / forensik"
for p in smbclient smbmap enum4linux ldap-utils snmp onesixtyone nbtscan cadaver \
         binwalk foremost steghide libimage-exiftool-perl radare2 gdb socat \
         netcat-openbsd tcpdump tshark zaproxy; do try "$p" apt "$p"; done

echo "=== [6] go: web fuzzing, XSS, secrets"
try naabu  bash -c "go install github.com/projectdiscovery/naabu/v2/cmd/naabu@latest"
try katana bash -c "go install github.com/projectdiscovery/katana/cmd/katana@latest"
try dnsx   bash -c "go install github.com/projectdiscovery/dnsx/cmd/dnsx@latest"
try dalfox bash -c "go install github.com/hahwul/dalfox/v2@latest"
try kxss   bash -c "go install github.com/Emoe/kxss@latest"
try gau    bash -c "go install github.com/lc/gau/v2/cmd/gau@latest"
try waybackurls bash -c "go install github.com/tomnomnom/waybackurls@latest"
try trufflehog bash -c "go install github.com/trufflesecurity/trufflehog/v3@latest"
try gitleaks   bash -c "go install github.com/gitleaks/gitleaks/v8@latest"
try kerbrute   bash -c "go install github.com/ropnop/kerbrute@latest"

echo "=== [7] pip: web & AD"
PIP="python3 -m pip install -q --user --break-system-packages"
for p in dirsearch wafw00f arjun xsstrike xsrfprobe sublist3r theHarvester sslyze impacket weevely; do
  try "$p" bash -c "$PIP $p"
done

echo "=== [8] gem"
try evil-winrm sudo gem install --no-document evil-winrm

echo "=== [9] git: tool yang cuma ada di repo"
clone() { local n="$1" repo="$2" run="$3"; git clone -q --depth 1 "https://github.com/$repo" "$B/../src-$n" 2>/dev/null || return 1; }
try commix    bash -c "rm -rf ~/.local/src-commix && git clone -q --depth 1 https://github.com/commixproject/commix ~/.local/src-commix && ln -sf ~/.local/src-commix/commix.py $B/commix && chmod +x $B/commix"
try jwt_tool  bash -c "rm -rf ~/.local/src-jwt && git clone -q --depth 1 https://github.com/ticarpi/jwt_tool ~/.local/src-jwt && ln -sf ~/.local/src-jwt/jwt_tool.py $B/jwt_tool && chmod +x $B/jwt_tool"
try paramspider bash -c "rm -rf ~/.local/src-ps && git clone -q --depth 1 https://github.com/devanshbatham/ParamSpider ~/.local/src-ps && ln -sf ~/.local/src-ps/paramspider.py $B/paramspider"
try testssl bash -c "rm -rf ~/.local/src-testssl && git clone -q --depth 1 https://github.com/drwetter/testssl.sh ~/.local/src-testssl && ln -sf ~/.local/src-testssl/testssl.sh $B/testssl"
try enum4linux-ng bash -c "rm -rf ~/.local/src-e4lng && git clone -q --depth 1 https://github.com/cddmp/enum4linux-ng ~/.local/src-e4lng && ln -sf ~/.local/src-e4lng/enum4linux-ng.py $B/enum4linux-ng && chmod +x $B/enum4linux-ng"
try ysoserial bash -c "curl -fsSL https://github.com/frohoff/ysoserial/releases/latest/download/ysoserial-all.jar -o $B/ysoserial.jar"

echo "=== [10] metasploit (unduh ~1.5 GB)"
if command -v msfconsole >/dev/null; then
  echo "  sudah ada"
else
  curl -fsSL https://raw.githubusercontent.com/rapid7/metasploit-omnibus/master/config/templates/metasploit-framework-wrappers/msfupdate.erb -o "$TMP/msfinstall"
  if [ -s "$TMP/msfinstall" ]; then
    chmod 755 "$TMP/msfinstall"
    if sudo "$TMP/msfinstall" >/dev/null 2>&1; then OK+=("metasploit"); echo "  OK    metasploit"
    else FAIL+=("metasploit"); echo "  GAGAL metasploit"; fi
  else
    FAIL+=("metasploit"); echo "  GAGAL metasploit (unduhan kosong)"
  fi
fi

echo "=== [11] database msf"
sudo systemctl enable --now postgresql >/dev/null 2>&1
timeout 120 msfdb init >/dev/null 2>&1 && echo "  msfdb siap" || echo "  msfdb dilewati"

echo
echo "================ RINGKASAN ================"
echo "berhasil: ${#OK[@]}"
echo "gagal   : ${#FAIL[@]}"
[ ${#FAIL[@]} -gt 0 ] && printf '  %s\n' "${FAIL[@]}"
echo "binary di: $B"
echo "==========================================="
