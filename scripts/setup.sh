#!/usr/bin/env bash
# Install backend and frontend dependencies into this checkout.
#   scripts/setup.sh                 # backend venv + frontend node_modules
#   scripts/setup.sh --with-browsers # also install Playwright's Chromium
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

find_python() {
  for candidate in "${PYTHON_BIN:-}" python3.12 python3.13 python3; do
    [ -n "$candidate" ] || continue
    if command -v "$candidate" >/dev/null 2>&1 &&
      "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
      echo "$candidate"
      return 0
    fi
  done
  echo "Python 3.12+ is required (set PYTHON_BIN to override)." >&2
  return 1
}

PYTHON="$(find_python)"
echo "==> Backend: creating virtual environment with $($PYTHON --version)"
"$PYTHON" -m venv "$ROOT/backend/.venv"
"$ROOT/backend/.venv/bin/python" -m pip install --quiet --upgrade pip
"$ROOT/backend/.venv/bin/python" -m pip install --quiet -r "$ROOT/backend/requirements-dev.txt"

echo "==> Frontend: installing locked npm dependencies"
(cd "$ROOT/frontend" && npm ci --no-audit --no-fund)

if [ "${1:-}" = "--with-browsers" ]; then
  echo "==> Installing Playwright Chromium"
  (cd "$ROOT/frontend" && npx playwright install chromium)
fi

if [ ! -f "$ROOT/.env" ]; then
  echo "==> No .env found. Using defaults; run scripts/configure-environment.sh to customize."
fi
echo "Setup complete."
