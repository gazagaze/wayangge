#!/usr/bin/env bash
# Installer untuk Termux, Linux, dan macOS
set -uo pipefail

REPO="https://github.com/gazagaze/wayangge.git"
DIR="${WAYANGGE_DIR:-$HOME/wayangge}"

echo "=== Wayangge Installer ==="
echo "Target: $DIR"

# Deteksi platform
if [ -n "${TERMUX_VERSION:-}" ]; then
    PLATFORM="termux"
elif [ "$(uname)" = "Darwin" ]; then
    PLATFORM="macos"
else
    PLATFORM="linux"
fi
echo "Platform: $PLATFORM"

# 1. Install dependensi sistem
if [ "$PLATFORM" = "termux" ]; then
    pkg update -y && pkg upgrade -y
    pkg install -y python git rust clang make binutils pkg-config libffi openssl libsodium
elif [ "$PLATFORM" = "macos" ]; then
    if ! command -v brew >/dev/null 2>&1; then
        echo "Homebrew tidak ditemukan. Install dulu: https://brew.sh"
        exit 1
    fi
    brew install python git
else
    if command -v apt >/dev/null 2>&1; then
        sudo apt update && sudo apt install -y python3 python3-pip git
    elif command -v dnf >/dev/null 2>&1; then
        sudo dnf install -y python3 python3-pip git
    elif command -v pacman >/dev/null 2>&1; then
        sudo pacman -S --noconfirm python python-pip git
    fi
fi

# 2. Clone repo
if [ -d "$DIR" ]; then
    echo "Repo sudah ada di $DIR, update..."
    cd "$DIR" && git pull
else
    git clone "$REPO" "$DIR"
    cd "$DIR"
fi

# 3. Install dependensi Python
cd "$DIR"
pip install -r requirements.txt

# 4. Setup environment
mkdir -p workspace var
if [ ! -f .env ]; then
    cat > .env <<'ENVEOF'
# Isi salah satu API key yang valid
# VENICE_API_KEY=
# ANTHROPIC_API_KEY=
# DEEPSEEK_API_KEY=
# GEMINI_API_KEY=
# OLLAMA_KEY=dummy
ENVEOF
    echo "File .env dibuat. Isi API key yang valid di $DIR/.env"
fi

# 5. Buat alias untuk Termux
if [ "$PLATFORM" = "termux" ]; then
    if ! grep -q "alias wayangge=" "$HOME/.bashrc" 2>/dev/null; then
        echo "alias wayangge='cd $DIR && ./run.sh'" >> "$HOME/.bashrc"
        echo "Alias 'wayangge' ditambahkan ke ~/.bashrc"
    fi
fi

echo ""
echo "=== Instalasi selesai ==="
echo "Lokasi: $DIR"
echo "Jalankan: cd $DIR && ./run.sh db ping"
echo "Untuk task: isi API key di $DIR/.env, lalu ./run.sh task \"...\""
