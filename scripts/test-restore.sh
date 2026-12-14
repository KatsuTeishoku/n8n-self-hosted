#!/bin/sh
# Non-destructive restore test: loads a dump into a TEMP database, compares table counts, drops it.
set -eu
. "$(dirname "$0")/lib.sh"
[ -f .env ] && . ./.env
DB="${POSTGRES_DB:-n8n}"; USERN="${POSTGRES_USER:-n8n}"; TMPDB="n8n_restore_test_$$"
NAME="${1:-$(readlink backups/latest 2>/dev/null || true)}"
[ -n "$NAME" ] || { echo "no backup found"; exit 1; }
psqlq() { $DC exec -T postgres psql -U "$USERN" -d "$1" -Atc "$2"; }
Q="select count(*) from information_schema.tables where table_schema='public'"

echo "checksums: $($DC exec -T backup sh -c "cd /backups/$NAME && sha256sum -c SHA256SUMS" | tr '\n' ' ')"
psqlq postgres "CREATE DATABASE $TMPDB" >/dev/null
trap 'psqlq postgres "DROP DATABASE IF EXISTS $TMPDB" >/dev/null 2>&1 || true' EXIT
$DC exec -T backup sh -c "gunzip -c /backups/$NAME/n8n_db.sql.gz" | $DC exec -T postgres psql -q -U "$USERN" -d "$TMPDB" -v ON_ERROR_STOP=1 >/dev/null
LIVE="$(psqlq "$DB" "$Q")"; REST="$(psqlq "$TMPDB" "$Q")"
LIVE_MIG="$(psqlq "$DB" 'select count(*) from migrations')"; REST_MIG="$(psqlq "$TMPDB" 'select count(*) from migrations')"
echo "backup: $NAME | tables live=$LIVE restored=$REST | migrations live=$LIVE_MIG restored=$REST_MIG"
if [ "$LIVE" = "$REST" ] && [ "$LIVE_MIG" = "$REST_MIG" ] && [ "$REST" -gt 0 ]; then
  echo "RESTORE TEST PASSED (temp db '$TMPDB' dropped on exit)"
else echo "RESTORE TEST FAILED"; exit 1; fi
