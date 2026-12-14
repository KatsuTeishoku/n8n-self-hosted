#!/bin/sh
# End-to-end verification of the whole stack. Exit code 0 only if every check passes.
# usage: scripts/verify.sh [--skip-restore-test]
. "$(dirname "$0")/lib.sh"
[ -f .env ] && . ./.env
HTTPS_PORT="${HTTPS_PORT:-8443}"; HTTP_PORT="${HTTP_PORT:-8080}"; HOST="${N8N_HOST:-localhost}"
URL="https://$HOST:$HTTPS_PORT"
CURL="curl -ks --max-time 15 --resolve $HOST:$HTTPS_PORT:127.0.0.1"
PASS=0; FAIL=0
ok()   { PASS=$((PASS+1)); printf '  %sPASS%s  %s\n' "$G" "$N" "$1"; }
bad()  { FAIL=$((FAIL+1)); printf '  %sFAIL%s  %s\n' "$R" "$N" "$1"; }
chk()  { if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }
sect() { printf '\n== %s ==\n' "$1"; }

sect "1. Containers"
for s in postgres n8n caddy backup; do
  st="$($DOCKER inspect -f '{{.State.Status}}/{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$($DC ps -q $s)" 2>/dev/null)"
  [ "$st" = "running/healthy" ] && ok "$s: $st" || bad "$s: $st"
done

sect "2. Network isolation"
chk "db_net is internal (no internet route)" "[ \"\$($DOCKER network inspect n8n-selfhosted_db_net -f '{{.Internal}}')\" = true ]"
chk "postgres publishes no host port"        "[ -z \"\$($DOCKER port n8n-postgres)\" ]"
chk "n8n publishes no host port"             "[ -z \"\$($DOCKER port n8n)\" ]"
chk "nothing on host listens on 5432/5678"   "! ss -ltn | grep -E ':(5432|5678)\\b'"
chk "only caddy publishes ports ($HTTP_PORT,$HTTPS_PORT)" "$DOCKER port n8n-caddy | grep -q ':$HTTPS_PORT' && $DOCKER port n8n-caddy | grep -q ':$HTTP_PORT'"
chk "n8n runs with no-new-privileges"        "$DOCKER inspect -f '{{.HostConfig.SecurityOpt}}' n8n | grep -q no-new-privileges"

sect "3. Reverse proxy, TLS and security headers ($URL)"
HDR="$($CURL -I "$URL/")"
chk "HTTPS responds 200 (HTTP/2)"            "echo \"$HDR\" | head -1 | grep -qE 'HTTP/2 200'"
chk "TLS cert issued by Caddy internal CA"   "echo | openssl s_client -connect 127.0.0.1:$HTTPS_PORT -servername $HOST 2>/dev/null | openssl x509 -noout -issuer | grep -qi caddy"
for h in strict-transport-security x-content-type-options x-frame-options referrer-policy permissions-policy; do
  chk "header present: $h" "echo \"$HDR\" | grep -qi '^$h:'"
done
chk "Server header hidden"                   "! echo \"$HDR\" | grep -qi '^server:'"
chk "HTTP :$HTTP_PORT redirects to HTTPS"    "curl -s -I --max-time 10 http://127.0.0.1:$HTTP_PORT/ -H 'Host: $HOST' | grep -qi '^location: https://'"

sect "4. n8n application via proxy"
chk '/healthz returns {"status":"ok"}'      "[ \"\$($CURL $URL/healthz)\" = '{\"status\":\"ok\"}' ]"
chk "UI (/) serves the n8n editor"           "$CURL $URL/ | grep -qi 'n8n'"
chk "REST API /rest/settings returns JSON"   "$CURL $URL/rest/settings | grep -q '\"data\"'"
chk "public API reachable (401 w/o key)"     "[ \"\$($CURL -o /dev/null -w '%{http_code}' $URL/api/v1/workflows)\" = 401 ]"
chk "WebSocket endpoint proxied (not 502/404)" "c=\$($CURL -o /dev/null -w '%{http_code}' -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==' '$URL/rest/push?pushRef=verify'); echo \"ws-status=\$c\" >&2; [ \"\$c\" != 502 ] && [ \"\$c\" != 404 ] && [ \"\$c\" != 000 ]"
if [ "$($CURL -o /dev/null -w '%{http_code}' "$URL/webhook/smoke-test")" = 404 ]; then
  echo "      (skip) smoke-test webhook not imported — see README 'Smoke-test workflow'"
else
  chk "published webhook answers through TLS proxy (tz Asia/Manila)" "$CURL $URL/webhook/smoke-test | grep -q 'Asia/Manila'"
fi
ENVOUT="$($DOCKER exec n8n printenv)"
for kv in TZ=Asia/Manila GENERIC_TIMEZONE=Asia/Manila N8N_PROXY_HOPS=1 EXECUTIONS_DATA_PRUNE=true EXECUTIONS_DATA_MAX_AGE=168 DB_TYPE=postgresdb "WEBHOOK_URL=$URL/"; do
  chk "n8n env $kv" "echo \"$ENVOUT\" | grep -qx '$kv'"
done
chk "N8N_ENCRYPTION_KEY set (value not shown)" "echo \"$ENVOUT\" | grep -q '^N8N_ENCRYPTION_KEY=.\{32,\}'"

sect "5. PostgreSQL"
psqlq() { $DC exec -T postgres psql -U "${POSTGRES_USER:-n8n}" -d "${POSTGRES_DB:-n8n}" -Atc "$1"; }
TABLES="$(psqlq "select count(*) from information_schema.tables where table_schema='public'")"
MIGS="$(psqlq "select count(*) from migrations")"
PGV="$(psqlq "show server_version")"
[ "$TABLES" -gt 20 ] 2>/dev/null && ok "n8n tables initialised: $TABLES tables, $MIGS migrations (PostgreSQL $PGV)" || bad "tables=$TABLES"
for t in workflow_entity credentials_entity execution_entity user; do chk "table exists: $t" "[ \"\$(psqlq \"select to_regclass('public.\\\"$t\\\"') is not null\")\" = t ]"; done

sect "6. Backups"
LATEST="$(readlink backups/latest 2>/dev/null)"
if [ -n "$LATEST" ]; then
  ok "latest backup: $LATEST"
  chk "SHA-256 checksums verify" "$DC exec -T backup sh -c 'cd /backups/$LATEST && sha256sum -c SHA256SUMS'"
  chk "db dump is valid gzip"    "$DC exec -T backup gzip -t /backups/$LATEST/n8n_db.sql.gz"
  chk "n8n data archive lists"   "$DC exec -T backup sh -c 'tar -tzf /backups/$LATEST/n8n_data.tar.gz | head -1'"
else bad "no backup yet — run scripts/backup.sh"; fi
chk "cron schedule installed in sidecar" "$DC exec -T backup grep -q backup.sh /etc/crontabs/root"
echo "      schedule: $($DC exec -T backup cat /etc/crontabs/root | cut -d/ -f1) (TZ ${TZ:-Asia/Manila}), retention ${BACKUP_RETENTION:-7}, sets on disk: $(ls -1d backups/[0-9]*-[0-9]* 2>/dev/null | wc -l)"
if [ "${1:-}" != "--skip-restore-test" ] && [ -n "$LATEST" ]; then
  sect "7. Restore test (temporary database, live DB untouched)"
  OUT="$("$PROJECT_DIR/scripts/test-restore.sh" 2>&1)"; echo "$OUT" | sed 's/^/      /'
  echo "$OUT" | grep -q 'RESTORE TEST PASSED' && ok "backup is restorable" || bad "restore test"
fi

printf '\n== RESULT: %s passed, %s failed ==\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
