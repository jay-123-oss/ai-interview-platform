#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UVICORN="$ROOT_DIR/.venv/bin/uvicorn"

export NO_PROXY="${NO_PROXY:-localhost,127.0.0.1}"
export no_proxy="${no_proxy:-localhost,127.0.0.1}"

PIDS=()
cleanup() {
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

start_svc() {
  local name="$1"
  local port="$2"
  local svc_dir="$ROOT_DIR/apps/services/$name"
  (
    cd "$svc_dir"
    PYTHONPATH="$svc_dir:$svc_dir/src" "$UVICORN" src.main:app --host 127.0.0.1 --port "$port"
  ) &
  PIDS+=($!)
}

start_svc auth-identity 8011
start_svc user-profile 8004
start_svc resume-document 8001
start_svc skills-intelligence 8002
start_svc agent-orchestration 8003
start_svc interview-mgmt 8005
start_svc evaluation 8006
start_svc career-intel 8007
start_svc analytics 8008
start_svc company-job 8009
start_svc research 8010
start_svc knowledge-rag 8012
start_svc notification 8013
start_svc file-media 8015
start_svc realtime-interview 8016
start_svc api-gateway 8090

(
  cd "$ROOT_DIR/apps/web"
  npm run start -- -p 3000
) &
PIDS+=($!)

echo "All 16 backend services + Next.js frontend started."
wait
