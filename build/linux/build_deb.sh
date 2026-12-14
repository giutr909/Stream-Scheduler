#!/usr/bin/env bash
# Gera o pacote .deb (Ubuntu e Debian) do Stream Scheduler no Linux.
# Uso: bash build/linux/build_deb.sh [amd64|arm64]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
ARCH="${1:-amd64}"

cd "$ROOT"

if [ -x "$ROOT/.venv/bin/python" ]; then
    PY="$ROOT/.venv/bin/python"
else
    PY="$(command -v python3)"
fi

"$PY" build/linux/build_deb.py --arch "$ARCH" --out "$ROOT/dist"
