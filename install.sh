#!/usr/bin/env bash
# Installer Wayangge — interaktif, multi-API
set -uo pipefail

REPO="https://github.com/gazagaze/wayangge.git"
DIR="${WAYANGGE_DIR:-$HOME/wayangge}"

echo "=========================================="
echo "  Wayangge Installer"
echo "=========================================="

# Deteksi platform
if [ -n "${TERMUX_VERSION:-}" ]; then
    PLATFORM="termux"
elif [ "$(uname)" = "Darwin" ]; then
    PLATFORM="macos"
else
    PLATFORM="linux"
fi
echo "Platform: $PLATFORM"
echo "Target: $DIR"

# 1. Install dependensi sistem
if [ "$PLATFORM" = "termux" ]; then
    pkg update -y && pkg upgrade -y
    pkg install -y python git rust clang make binutils pkg-config libffi openssl libsodium
elif [ "$PLATFORM" = "macos" ]; then
    command -v brew >/dev/null 2>&1 || { echo "Install Homebrew dulu: https://brew.sh"; exit 1; }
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
    echo "Repo sudah ada, update..."
    cd "$DIR" && git pull
else
    git clone "$REPO" "$DIR"
    cd "$DIR"
fi

# 3. Install dependensi Python
cd "$DIR"
pip install -r requirements.txt

# 4. Setup .env interaktif
ENV_FILE="$DIR/.env"
if [ -f "$ENV_FILE" ]; then
    echo ""
    echo "File .env sudah ada. Timpa? (y/N)"
    read -r OVERWRITE
    if [ "$OVERWRITE" != "y" ] && [ "$OVERWRITE" != "Y" ]; then
        echo "Lewati setup API key."
        SKIP_ENV=1
    fi
fi

if [ -z "${SKIP_ENV:-}" ]; then
    echo ""
    echo "=== Setup API Key (bisa pilih banyak) ==="
    echo "Wayangge mendukung multi-API: jika satu gagal, fallback ke yang lain."
    echo ""

    : > "$ENV_FILE"
    echo "# API keys Wayangge — diisi otomatis oleh installer" >> "$ENV_FILE"

    # DeepSeek
    echo -n "DeepSeek API key (sk-...), kosongkan jika tidak: "
    read -r DEEPSEEK_KEY
    if [ -n "$DEEPSEEK_KEY" ]; then
        echo "DEEPSEEK_API_KEY=$DEEPSEEK_KEY" >> "$ENV_FILE"
        echo "  ✓ DeepSeek disimpan"
    fi

    # Anthropic
    echo -n "Anthropic API key (sk-ant-...), kosongkan jika tidak: "
    read -r ANTHROPIC_KEY
    if [ -n "$ANTHROPIC_KEY" ]; then
        echo "ANTHROPIC_API_KEY=$ANTHROPIC_KEY" >> "$ENV_FILE"
        echo "  ✓ Anthropic disimpan"
    fi

    # Gemini
    echo -n "Gemini API key, kosongkan jika tidak: "
    read -r GEMINI_KEY
    if [ -n "$GEMINI_KEY" ]; then
        echo "GEMINI_API_KEY=$GEMINI_KEY" >> "$ENV_FILE"
        echo "  ✓ Gemini disimpan"
    fi

    # Venice
    echo -n "Venice API key, kosongkan jika tidak: "
    read -r VENICE_KEY
    if [ -n "$VENICE_KEY" ]; then
        echo "VENICE_API_KEY=$VENICE_KEY" >> "$ENV_FILE"
        echo "  ✓ Venice disimpan"
    fi

    # Groq (opsional, perlu tambah di models.yaml)
    echo -n "Groq API key (gsk_...), kosongkan jika tidak: "
    read -r GROQ_KEY
    if [ -n "$GROQ_KEY" ]; then
        echo "GROQ_API_KEY=$GROQ_KEY" >> "$ENV_FILE"
        echo "  ✓ Groq disimpan"
    fi

    # Ollama (lokal)
    echo -n "Pakai Ollama lokal? (y/N): "
    read -r USE_OLLAMA
    if [ "$USE_OLLAMA" = "y" ] || [ "$USE_OLLAMA" = "Y" ]; then
        echo "OLLAMA_KEY=dummy" >> "$ENV_FILE"
        echo "  ✓ Ollama disimpan (pastikan 'ollama serve' jalan)"
    fi

    chmod 600 "$ENV_FILE"
    echo ""
    echo "File .env dibuat di $ENV_FILE"
fi

# 5. Setup direktori
mkdir -p "$DIR/workspace" "$DIR/var"

# 6. Alias Termux
if [ "$PLATFORM" = "termux" ]; then
    if ! grep -q "alias wayangge=" "$HOME/.bashrc" 2>/dev/null; then
        echo "alias wayangge='cd $DIR/neural-core && ./chat.sh'" >> "$HOME/.bashrc"
        echo "Alias 'wayangge' ditambahkan (langsung chat)"
    fi
fi

# 7. Selesai
echo ""
echo "=========================================="
echo "  Instalasi selesai!"
echo "=========================================="
echo "Lokasi: $DIR"
echo ""
echo "Chat langsung:"
echo "  cd $DIR/neural-core && ./chat.sh"
echo ""
echo "Atau perintah lain:"
echo "  cd $DIR/neural-core && ./run.sh db ping"
echo "  cd $DIR/neural-core && ./run.sh task \"...\""
