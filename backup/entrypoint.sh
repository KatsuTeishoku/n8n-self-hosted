#!/bin/sh
# Generates the crontab from BACKUP_CRON, then runs busybox crond in the foreground.
set -eu
CRON_EXPR="${BACKUP_CRON:-30 2 * * *}"
mkdir -p /etc/crontabs
# crond jobs inherit this container's environment (PG*, BACKUP_RETENTION, TZ).
printf '%s /scripts/backup.sh >> /proc/1/fd/1 2>&1\n' "$CRON_EXPR" > /etc/crontabs/root
echo "[backup] schedule: '$CRON_EXPR' (TZ=${TZ:-UTC}), retention: ${BACKUP_RETENTION:-7}"
exec crond -f -l 8
