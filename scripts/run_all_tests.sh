#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$ROOT_DIR/.venv/bin/python"

export NO_PROXY="${NO_PROXY:-localhost,127.0.0.1}"
export no_proxy="${no_proxy:-localhost,127.0.0.1}"

echo "=== Running packages/shared-python tests ==="
(cd "$ROOT_DIR/packages/shared-python" && "$PYTHON" -m pytest -q)

for svc in "$ROOT_DIR"/apps/services/*; do
  echo "=== Running $(basename "$svc") tests ==="
  (cd "$svc" && PYTHONPATH=. "$PYTHON" -m pytest -q)
done

echo "All backend test suites passed!"
