# Self-hosted n8n — Docker, reverse proxy, automated backups

100 % free / open-source stack: **n8n** + **PostgreSQL 16** + **Caddy 2** (TLS, security headers) + a **backup sidecar** (cron).

```
Browser / webhook caller --HTTPS 8443--> Caddy --> n8n:5678 --> PostgreSQL:5432
                                           (proxy_net)   (db_net, internal-only)
                                backup sidecar (db_net) --> pg_dump + n8n data archive --> ./backups
```

## Quick start
```bash
cd /workspace/n8n-self-hosted
./scripts/generate-env.sh          # creates .env (chmod 600) with random secrets
sudo docker compose up -d --build  # drop sudo if your user is in the docker group
sudo docker compose ps             # all four services -> healthy
open https://localhost:8443        # accept the self-signed cert, create the owner account
```
Ports: **8443** HTTPS, **8080** HTTP (redirects to HTTPS). PostgreSQL and n8n are *not* published on the host.

## Verify
```bash
./scripts/benchmark.sh               # latency, resources, backup/restore benchmark -> test-evidence/
./scripts/verify.sh                 # 44 checks: health, isolation, TLS, headers, /healthz, DB, backups, restore test
curl -kI https://localhost:8443/    # security headers
curl -k  https://localhost:8443/healthz   # {"status":"ok"}
```

## Backups
| Item | Value |
|---|---|
| Schedule | daily 02:30 Asia/Manila (`BACKUP_CRON` in `.env`) |
| Retention | newest 7 sets (`BACKUP_RETENTION`) |
| Contents | `n8n_db.sql.gz` (pg_dump), `n8n_data.tar.gz` (n8n config volume), `manifest.txt`, `SHA256SUMS` |
| Location | `./backups/<YYYYMMDD-HHMMSS>/` (+ `latest` symlink); files are root-only (mode 600) — use `sudo` to read them |

```bash
./scripts/backup.sh                       # run a backup now
./scripts/test-restore.sh                 # non-destructive: load latest dump into a temp DB, compare, drop
./scripts/restore.sh latest               # verify checksums only (dry run)
./scripts/restore.sh <name|latest> --yes  # DESTRUCTIVE restore of DB + n8n data
```
Copy `./backups` **and** your `.env` (especially `N8N_ENCRYPTION_KEY`) off-machine regularly — a backup on the same disk is not a disaster-recovery plan.

## Smoke-test workflow
`workflows/smoke-test-webhook.json` is a tiny webhook workflow:
```bash
sudo docker cp workflows/smoke-test-webhook.json n8n:/tmp/wf.json
sudo docker exec n8n n8n import:workflow --input=/tmp/wf.json
sudo docker exec n8n n8n publish:workflow --id=smoketest00000001 && sudo docker compose restart n8n
curl -k https://localhost:8443/webhook/smoke-test      # {"status":"ok","tz":"GMT+8 Asia/Manila"}
```
Delete it in the UI when you no longer need it.

## Going to production (real domain + Let's Encrypt)
1. DNS A/AAAA record `n8n.example.com` -> server IP; open TCP 80/443 (and UDP 443).
2. `.env`: `N8N_HOST=n8n.example.com`, `WEBHOOK_URL=https://n8n.example.com/`, `HTTP_PORT=80`, `HTTPS_PORT=443`.
3. `caddy/Caddyfile`: delete the `tls internal` line (and set `email you@example.com` in the global block).
4. `sudo docker compose up -d` — Caddy obtains and renews the certificate automatically.

## This sandbox box only
Docker was installed from Debian packages and `dockerd` was started by hand (no systemd). `scripts/box-docker-setup.sh` restarts it and re-adds the iptables allow rule if the box is rebuilt/rebooted.

## Layout
```
docker-compose.yml  .env(.example)  .gitignore  README.md
caddy/Caddyfile     backup/{Dockerfile,entrypoint.sh}
scripts/{backup,restore,test-restore,verify,generate-env,lib,box-docker-setup}.sh
workflows/  backups/  docs/  test-evidence/
```
