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

echo "[CHECK] Python version: $PY_VER"
if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 10 ]; }; then
    echo "[FAIL] Python >= 3.10 required (found $PY_VER)"
    exit 1
fi
echo "[PASS] Python >= 3.10"

# 2) Read current version before install (AIINSTALL-017)
CURRENT_VER=$($PYTHON -c "import dierdanao; print(dierdanao.__version__)" 2>/dev/null || echo "")
if [ -n "$CURRENT_VER" ]; then
    echo "[CHECK] Currently installed: dierdanao $CURRENT_VER"
else
    echo "[CHECK] dierdanao not currently installed"
fi

# 3) Install package (PyPI first, local build as fallback)
echo ""
echo "[STEP] Installing dierdanao (via PyPI)..."
PIP_LOG=$(mktemp)
INSTALL_OK=false
if $PYTHON -m pip install dierdanao >"$PIP_LOG" 2>&1; then
    tail -3 "$PIP_LOG"
    echo "[PASS] dierdanao installed from PyPI"
    INSTALL_OK=true
else
    echo "[INFO] PyPI install failed, falling back to local build..."
    echo "[STEP] Installing dierdanao (from local source)..."
    if $PYTHON -m pip install -e . >"$PIP_LOG" 2>&1; then
        tail -3 "$PIP_LOG"
        echo "[PASS] dierdanao installed from local source"
        INSTALL_OK=true
    else
        echo "[FAIL] pip install failed. Last 20 lines:"
        tail -20 "$PIP_LOG"
        rm -f "$PIP_LOG"
        exit 1
    fi
fi
rm -f "$PIP_LOG"

# 4) Version comparison report (AIINSTALL-018)
echo ""
NEW_VER=$($PYTHON -c "import dierdanao; print(dierdanao.__version__)" 2>/dev/null || echo "unknown")
ALREADY_LATEST=false

if [ -z "$CURRENT_VER" ] && [ -n "$NEW_VER" ]; then
    echo "[PASS] dierdanao $NEW_VER installed"          # 全新安装
elif [ "$CURRENT_VER" = "$NEW_VER" ]; then
    echo "[INFO] dierdanao $NEW_VER already latest"      # 已是最新版
    ALREADY_LATEST=true
elif [ -n "$CURRENT_VER" ] && [ -n "$NEW_VER" ]; then
    echo "[PASS] dierdanao upgraded: $CURRENT_VER → $NEW_VER"  # 版本升级
fi

# 5) Embedding init (skip if already latest)
if [ "$ALREADY_LATEST" = true ]; then
    echo ""
    echo "[INFO] Version unchanged, skipping Embedding init"
else
    echo ""
    EMBED_URL="${OPENMEM_EMBEDDING_BASE_URL:-}"
    EMBED_KEY="${OPENMEM_EMBEDDING_API_KEY:-}"

    if [ -z "$EMBED_URL" ]; then
        echo "[WARN] OPENMEM_EMBEDDING_BASE_URL is not set"
        echo "       Set it via environment variable or .env file:"
        echo "       export OPENMEM_EMBEDDING_BASE_URL=http://localhost:8080/v1"
        echo "       export OPENMEM_EMBEDDING_API_KEY=sk-your-key"
    else
        echo "[CHECK] Embedding API: $EMBED_URL"

        echo ""
        echo "[STEP] Initializing memory engine..."

        INIT_FLAGS="--json"
        if [ "${OPENMEM_WRITE_CONFIG:-}" = "true" ]; then
            INIT_FLAGS="$INIT_FLAGS --write-config"
        fi
        if [ "${OPENMEM_NO_API_KEY:-}" = "true" ]; then
            INIT_FLAGS="$INIT_FLAGS --no-api-key"
        fi

        INIT_LOG=$(mktemp)
        if open-mem init $INIT_FLAGS >"$INIT_LOG" 2>&1; then
            echo "[PASS] Memory engine initialized"
        else
            echo "[WARN] Memory engine init failed — Embedding service may not be reachable"
            echo "       Check: curl ${EMBED_URL}/models"
            echo "       Last output:"
            tail -5 "$INIT_LOG"
        fi
        rm -f "$INIT_LOG"
    fi
fi

# 6) Done
echo ""
echo "=========================================="
echo "  [PASS] Installation complete!"
echo "=========================================="
echo ""
echo "Next steps (your AI agent should handle these):"
echo "  1. Deploy skills:    dierdanao init"
echo "  2. Verify install:   open-mem-doctor --output json"
echo ""
