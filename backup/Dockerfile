FROM postgres:16-alpine
# tzdata => cron + backup names follow Asia/Manila; tar/gzip/sha256sum come from busybox
RUN apk add --no-cache tzdata
COPY entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
