#!/bin/sh
# Benchmark of the running stack. Adds one extra backup set (retention prunes it later)
# and restores only into a temporary database. Writes test-evidence/benchmark-results.{txt,json}
set -u
. "$(dirname "$0")/lib.sh"
[ -f .env ] && . ./.env
HTTPS_PORT="${HTTPS_PORT:-8443}"; HTTP_PORT="${HTTP_PORT:-8080}"
N=20
OUT="$PROJECT_DIR/test-evidence"; mkdir -p "$OUT"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

# measure_lat URL -> "min p50 p95 mean max bad" in ms
measure_lat() {
  i=0; : > "$TMP/l"
  while [ $i -lt $N ]; do
    curl -ks -o /dev/null --max-time 20 -w '%{time_total} %{http_code}\n' "$@" >> "$TMP/l"; i=$((i+1))
  done
  awk -F' ' '{a[NR]=$1*1000; s+=$1*1000; if ($2 !~ /^(2|3)/) bad++}
    END { for(i=1;i<=NR;i++) for(j=i+1;j<=NR;j++) if(a[j]<a[i]){t=a[i];a[i]=a[j];a[j]=t}
      p50=(NR%2)?a[(NR+1)/2]:(a[NR/2]+a[NR/2+1])/2; k=int(0.95*NR+0.999);
      printf "%.2f %.2f %.2f %.2f %.2f %d\n", a[1], p50, a[k], s/NR, a[NR], bad+0 }' "$TMP/l"
}

echo "Benchmark of /workspace/n8n-self-hosted - $(date '+%F %T %Z')" > "$OUT/benchmark-results.txt"
echo "Samples per latency test: $N requests, sequential, from the same host (curl)" >> "$OUT/benchmark-results.txt"

echo "" >> "$OUT/benchmark-results.txt"; echo "== 1. Container resources (docker stats --no-stream, idle stack) ==" >> "$OUT/benchmark-results.txt"
$DOCKER stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.PIDs}}' n8n-postgres n8n n8n-caddy n8n-backup > "$TMP/stats"
cat "$TMP/stats" >> "$OUT/benchmark-results.txt"

echo "" >> "$OUT/benchmark-results.txt"; echo "== 2. Latency (ms): min / p50 / p95 / mean / max / non-2xx-3xx ==" >> "$OUT/benchmark-results.txt"
HZ="$(measure_lat --resolve localhost:$HTTPS_PORT:127.0.0.1 https://localhost:$HTTPS_PORT/healthz)"
RD="$(measure_lat --resolve localhost:$HTTP_PORT:127.0.0.1 http://localhost:$HTTP_PORT/healthz)"
WH="$(measure_lat --resolve localhost:$HTTPS_PORT:127.0.0.1 https://localhost:$HTTPS_PORT/webhook/smoke-test)"
UI="$(measure_lat --resolve localhost:$HTTPS_PORT:127.0.0.1 https://localhost:$HTTPS_PORT/)"
printf '%-34s %s\n' "HTTPS /healthz" "$HZ" "HTTP :$HTTP_PORT -> HTTPS redirect" "$RD" "HTTPS published webhook" "$WH" "HTTPS editor page /" "$UI" >> "$OUT/benchmark-results.txt"

echo "" >> "$OUT/benchmark-results.txt"; echo "== 3. Backup / restore ==" >> "$OUT/benchmark-results.txt"
T0=$(date +%s.%N); ./scripts/backup.sh > "$TMP/b" 2>&1; T1=$(date +%s.%N)
BT=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.2f", b-a}')
L="$(readlink backups/latest)"
SZ="$($DOCKER run --rm -v "$PROJECT_DIR/backups:/b:ro" --entrypoint sh n8n-selfhosted-backup:local -c "cd /b/$L && du -k n8n_db.sql.gz n8n_data.tar.gz . | awk '{print \$1}' | tr '\n' ' ' && du -sb n8n_db.sql.gz n8n_data.tar.gz | awk '{print \$1}' | tr '\n' ' '")"
set -- $SZ
DBK=$1; DAK=$2; TOTK=$3; DBB=$4; DAB=$5
T0=$(date +%s.%N); ./scripts/test-restore.sh > "$TMP/r" 2>&1; T1=$(date +%s.%N)
RT=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.2f", b-a}')
{
 echo "latest backup set: $L"
 echo "backup execution time (wall, incl. docker compose exec): ${BT} s"
 echo "n8n_db.sql.gz:   ${DBK} KB (${DBB} bytes)"
 echo "n8n_data.tar.gz: ${DAK} KB (${DAB} bytes)"
 echo "total set size:  ${TOTK} KB (du -k of the directory)"
 echo "restore test (checksum + temp DB load + compare + drop): ${RT} s"
 sed 's/^/   /' "$TMP/r"
} >> "$OUT/benchmark-results.txt"

echo "" >> "$OUT/benchmark-results.txt"; echo "== 4. verify.sh re-confirmation ==" >> "$OUT/benchmark-results.txt"
./scripts/verify.sh > "$TMP/v" 2>&1; VRC=$?
grep -E 'RESULT' "$TMP/v" >> "$OUT/benchmark-results.txt"
$DC ps --format 'table {{.Service}}\t{{.Status}}' >> "$OUT/benchmark-results.txt"

python3 - "$OUT/benchmark-results.json" "$TMP/stats" "$HZ" "$RD" "$WH" "$UI" "$BT" "$RT" "$L" "$DBK" "$DAK" "$TOTK" "$DBB" "$DAB" "$(grep -E 'RESULT' "$TMP/v")" "$N" <<'PY'
import json,sys,datetime
a=sys.argv
def lat(s):
    m,p50,p95,me,mx,bad=[float(x) for x in s.split()]
    return dict(min_ms=m,p50_ms=p50,p95_ms=p95,mean_ms=me,max_ms=mx,non_2xx_3xx=int(bad))
import re
stats=[]
for line in open(a[2]).read().splitlines()[1:]:
    p=line.split()
    if len(p)>=7:
        stats.append(dict(container=p[0],cpu=p[1],mem_usage=" ".join(p[2:5]),mem_percent=p[5],pids=int(p[6])))
out=dict(generated=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
 samples_per_latency_test=int(a[16]),containers=stats,
 latency_ms={"https_healthz":lat(a[3]),"http_to_https_redirect":lat(a[4]),"https_webhook_smoke_test":lat(a[5]),"https_editor_root":lat(a[6])},
 backup=dict(set=a[9],execution_seconds=float(a[7]),db_dump_kb=int(a[10]),db_dump_bytes=int(a[13]),n8n_data_kb=int(a[11]),n8n_data_bytes=int(a[14]),total_kb=int(a[12])),
 restore_test_seconds=float(a[8]),verify_result=a[15].strip())
json.dump(out,open(a[1],"w"),indent=2)
PY
cat "$OUT/benchmark-results.txt"
exit $VRC
