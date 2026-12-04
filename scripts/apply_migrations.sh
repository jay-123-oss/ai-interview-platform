#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Applying all SQL migrations in db/migrations/ to interview-postgres-1..."
for f in "$ROOT_DIR"/db/migrations/*.sql; do
  echo "-> $(basename "$f")"
  docker exec -i interview-postgres-1 psql -U interview_user -d interview_db < "$f" 2>&1 || true
done
echo "Done."
