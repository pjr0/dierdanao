#!/bin/bash
set -e

echo "=========================================="
echo "  dierdanao — Second Brain Installer"
echo "=========================================="
echo ""

# 1) Check Python version
PYTHON=$(command -v python3 || command -v python)
if [ -z "$PYTHON" ]; then
    echo "[FAIL] Python not found. Please install Python >= 3.10"
    exit 1
fi

PY_VER=$($PYTHON -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PY_MAJOR=$($PYTHON -c 'import sys; print(sys.version_info.major)')
PY_MINOR=$($PYTHON -c 'import sys; print(sys.version_info.minor)')

if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 10 ]; }; then
    echo "[FAIL] Python >= 3.10 required (found $PY_VER)"
    exit 1
fi
echo "[PASS] Python $PY_VER"

# 2) Install package
echo ""
echo "[STEP] Installing dierdanao..."
$PYTHON -m pip install -e . 2>&1 | tail -3
echo "[PASS] dierdanao installed"

# 3) Check Embedding API config
echo ""
EMBED_URL="${OPENMEM_EMBEDDING_BASE_URL:-}"
EMBED_KEY="${OPENMEM_EMBEDDING_API_KEY:-}"

if [ -z "$EMBED_URL" ]; then
    echo "[WARN] OPENMEM_EMBEDDING_BASE_URL is not set"
    echo "       Create a .env file or set environment variable:"
    echo "       export OPENMEM_EMBEDDING_BASE_URL=http://localhost:8080/v1"
    echo "       export OPENMEM_EMBEDDING_API_KEY=sk-your-key"
else
    echo "[INFO] Embedding API: $EMBED_URL"

    # 4) Initialize engine if possible
    echo ""
    echo "[STEP] Initializing memory engine..."
    if open-mem init --json 2>/dev/null; then
        echo "[PASS] Memory engine initialized"
    else
        echo "[WARN] Memory engine init failed — you may need to configure it manually"
    fi
fi

# 5) Done
echo ""
echo "=========================================="
echo "  Installation complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Ask your AI agent: \"帮我安装 dierdanao 插件\""
echo "     Or manually run: dierdanao init"
echo "  2. Configure Embedding API in .env or environment variables"
echo "  3. Verify: open-mem-doctor --output json"
echo ""
