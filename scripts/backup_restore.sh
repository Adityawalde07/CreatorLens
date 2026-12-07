#!/usr/bin/env bash
# Backup and restore verification drill for CreatorLens PostgreSQL (K-4).
set -euo pipefail

: "${DATABASE_URL:?Set DATABASE_URL before running the backup/restore drill}"
BACKUP_DIR="${BACKUP_DIR:-/tmp/creatorlens-backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DUMP_FILE="${BACKUP_DIR}/creatorlens-${TIMESTAMP}.sql.gz"
VERIFY_DB="creatorlens_restore_verify_${TIMESTAMP,,}"

mkdir -p "${BACKUP_DIR}"
echo "==> Dumping database to ${DUMP_FILE}"
pg_dump --no-owner --no-privileges "${DATABASE_URL}" | gzip > "${DUMP_FILE}"
sha256sum "${DUMP_FILE}" > "${DUMP_FILE}.sha256"

echo "==> Creating temporary verification database ${VERIFY_DB}"
ADMIN_URL="$(echo "${DATABASE_URL}" | sed -E 's|/[^/?]+(\?.*)?$|/postgres\1|')"
psql "${ADMIN_URL}" -c "CREATE DATABASE \"${VERIFY_DB}\";"

RESTORE_URL="$(echo "${DATABASE_URL}" | sed -E "s|/[^/?]+(\?.*)?$|/${VERIFY_DB}\1|")"
trap 'psql "${ADMIN_URL}" -c "DROP DATABASE IF EXISTS \"${VERIFY_DB}\";" >/dev/null 2>&1 || true' EXIT

echo "==> Restoring compressed dump into ${VERIFY_DB}"
gzip -dc "${DUMP_FILE}" | psql -v ON_ERROR_STOP=1 "${RESTORE_URL}" >/dev/null

echo "==> Checking restored row counts"
psql "${RESTORE_URL}" -c "SELECT COUNT(*) AS users_count FROM users;"
psql "${RESTORE_URL}" -c "SELECT COUNT(*) AS audit_events_count FROM audit_events;"

echo "OK: Backup and restore drill succeeded for ${DUMP_FILE}"
