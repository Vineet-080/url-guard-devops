#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${1:-./backups}"
DB_PATH="${URL_GUARD_DB_PATH:-./backend/data/url_guard.db}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"

mkdir -p "$BACKUP_DIR"
if [ -f "$DB_PATH" ]; then
  cp "$DB_PATH" "${BACKUP_DIR}/url_guard_${TIMESTAMP}.db"
  echo "Backup created: ${BACKUP_DIR}/url_guard_${TIMESTAMP}.db"
else
  echo "Database file not found at $DB_PATH"
  exit 1
fi
