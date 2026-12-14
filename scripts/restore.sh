#!/bin/sh
# Restore PostgreSQL + n8n data from a backup set, after verifying SHA-256 checksums.
# usage: scripts/restore.sh [<backup-name>|latest] --yes      (DESTRUCTIVE: replaces live data)
set -eu
. "$(dirname "$0")/lib.sh"
NAME="${1:-latest}"; CONFIRM="${2:-}"
[ -f .env ] && . ./.env
DB="${POSTGRES_DB:-n8n}"; USERN="${POSTGRES_USER:-n8n}"

if [ "$NAME" = "latest" ]; then NAME="$(readlink backups/latest 2>/dev/null || true)"; fi
[ -n "$NAME" ] && [ -d "backups/$NAME" ] || { echo "${R}backup not found: $NAME${N}"; exit 1; }

echo "Backup set : backups/$NAME"
echo "[1/5] verifying SHA-256 checksums ..."
$DC exec -T backup sh -c "cd /backups/$NAME && sha256sum -c SHA256SUMS"

if [ "$CONFIRM" != "--yes" ]; then
  echo "${Y}Checksums OK. This will REPLACE the live database '$DB' and n8n data volume.${N}"
  echo "Re-run with:  scripts/restore.sh $NAME --yes"; exit 0
fi

echo "[2/5] stopping n8n + proxy (postgres stays up) ..."
$DC stop caddy n8n

echo "[3/5] recreating database '$DB' and loading dump ..."
$DC exec -T postgres psql -U "$USERN" -d postgres -v ON_ERROR_STOP=1 \
  -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='$DB' AND pid<>pg_backend_pid();" \
  -c "DROP DATABASE IF EXISTS \"$DB\";" -c "CREATE DATABASE \"$DB\" OWNER \"$USERN\";" >/dev/null
$DC exec -T backup sh -c "gunzip -c /backups/$NAME/n8n_db.sql.gz" | $DC exec -T postgres psql -q -U "$USERN" -d "$DB" -v ON_ERROR_STOP=1 >/dev/null

echo "[4/5] restoring n8n data volume ..."
$DOCKER run --rm --volumes-from n8n -v "$PROJECT_DIR/backups:/backups:ro" --entrypoint sh n8n-selfhosted-backup:local \
  -c "find /home/node/.n8n -mindepth 1 -delete && tar -xzf /backups/$NAME/n8n_data.tar.gz -C /home/node/.n8n"

echo "[5/5] starting n8n + proxy ..."
$DC up -d n8n caddy
echo "${G}Restore complete from $NAME.${N} Run scripts/verify.sh to confirm."
