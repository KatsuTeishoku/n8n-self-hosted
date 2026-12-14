#!/bin/sh
# Backup: pg_dump (gzip) + n8n data volume archive + SHA-256 checksums + retention.
# Runs INSIDE the backup sidecar (cron). If invoked on the host it re-executes itself in the sidecar.
set -eu
if [ -z "${IN_BACKUP_CONTAINER:-}" ]; then
  . "$(dirname "$0")/lib.sh"
  exec $DC exec -T backup /scripts/backup.sh "$@"
fi

BACKUP_DIR="${BACKUP_DIR:-/backups}"
N8N_DATA="${N8N_DATA:-/n8n-data}"
RETENTION="${BACKUP_RETENTION:-7}"
umask 077

STAMP="$(date +%Y%m%d-%H%M%S)"
TMP="$BACKUP_DIR/.tmp-$STAMP"
FINAL="$BACKUP_DIR/$STAMP"
mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT

echo "[backup] $(date '+%F %T %Z') starting -> $FINAL"

# 1) PostgreSQL logical dump (portable, no owner/ACL so it can restore anywhere)
pg_dump --no-owner --no-privileges --format=plain | gzip -9 > "$TMP/n8n_db.sql.gz"
gzip -t "$TMP/n8n_db.sql.gz"

# 2) n8n data volume (config file, encryption key copy, custom nodes, binary data)
tar -czf "$TMP/n8n_data.tar.gz" -C "$N8N_DATA" .
gzip -t "$TMP/n8n_data.tar.gz"

# 3) manifest + checksums
{
  echo "created=$(date '+%F %T %Z')"
  echo "database=$PGDATABASE"
  echo "pg_version=$(psql -Atc 'show server_version')"
  echo "tables=$(psql -Atc "select count(*) from information_schema.tables where table_schema='public'")"
} > "$TMP/manifest.txt"
( cd "$TMP" && sha256sum n8n_db.sql.gz n8n_data.tar.gz manifest.txt > SHA256SUMS && sha256sum -c SHA256SUMS >/dev/null )

# 4) publish atomically
mv "$TMP" "$FINAL"; trap - EXIT
ln -sfn "$STAMP" "$BACKUP_DIR/latest"

# 5) retention: keep newest $RETENTION
COUNT=0
for d in $(ls -1d "$BACKUP_DIR"/[0-9]*-[0-9]* 2>/dev/null | sort -r); do
  COUNT=$((COUNT+1))
  if [ "$COUNT" -gt "$RETENTION" ]; then echo "[backup] retention: removing $(basename "$d")"; rm -rf "$d"; fi
done

echo "[backup] done: $STAMP ($(du -sh "$FINAL" | cut -f1)), kept $(ls -1d "$BACKUP_DIR"/[0-9]*-[0-9]* | wc -l)/$RETENTION"
