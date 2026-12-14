# Self-hosted n8n — Docker, reverse proxy, automated backups

This is a 100% free, open-source stack: **n8n**, **PostgreSQL 16**, **Caddy 2** (TLS and security headers), and a **backup sidecar** that runs on a schedule.

```
Browser / webhook caller --HTTPS 8443--> Caddy --> n8n:5678 --> PostgreSQL:5432
                                           (proxy_net)   (db_net, internal-only)
                                backup sidecar (db_net) --> pg_dump + n8n data archive --> ./backups
```

## Quick start

HTTPS uses port **8443**. HTTP uses port **8080** and redirects to HTTPS. PostgreSQL and n8n are *not* published on the host. When all four services are healthy, open https://localhost:8443, accept the self-signed certificate, and create the owner account.

### Windows (Docker Desktop)

Start Docker Desktop and wait until it shows Running. In Command Prompt, from this folder:

```bat
scripts\generate-env.cmd
startN8Nserver.cmd
```

Run `generate-env.cmd` once. It will not overwrite an existing `.env`. It prints `N8N_ENCRYPTION_KEY`; save that value. Without it, stored credentials cannot be decrypted. `startN8Nserver.cmd` runs `docker compose up -d` and prints the service status. `stopN8Nserver.cmd` runs `docker compose down` and leaves workflows and the database in place.

`verify.sh`, `backup.sh`, and `benchmark.sh` are bash scripts, as are `restore.sh` and `test-restore.sh`. Run them from Git Bash or WSL in this folder. You do not need those scripts to open the n8n editor.

### Linux
```bash
cd /workspace/n8n-self-hosted
./scripts/generate-env.sh          # creates .env (chmod 600) with random secrets
sudo docker compose up -d --build  # omit sudo if your user is in the docker group
sudo docker compose ps             # all four services should be healthy
open https://localhost:8443        # accept the self-signed cert, create the owner account
```

## Verify

On Windows, run these from Git Bash or WSL in this folder.

```bash
./scripts/benchmark.sh               # latency, resources, backup/restore benchmark -> test-evidence/
./scripts/verify.sh                 # 44 checks: health, isolation, TLS, headers, /healthz, DB, backups, restore test
curl -kI https://localhost:8443/    # security headers
curl -k  https://localhost:8443/healthz   # {"status":"ok"}
```

## Backups
| Item | Value |
|---|---|
| Schedule | Daily at 02:30 Asia/Manila (`BACKUP_CRON` in `.env`) |
| Retention | The 7 newest sets (`BACKUP_RETENTION`) |
| Contents | `n8n_db.sql.gz` (pg_dump), `n8n_data.tar.gz` (n8n config volume), `manifest.txt`, `SHA256SUMS` |
| Location | `./backups/<YYYYMMDD-HHMMSS>/` (plus a `latest` symlink). The files are readable only by root (mode 600), so use `sudo` to read them. |

```bash
./scripts/backup.sh                       # run a backup now
./scripts/test-restore.sh                 # non-destructive: load the latest dump into a temporary database, compare it, then drop that database
./scripts/restore.sh latest               # verify checksums only (dry run)
./scripts/restore.sh <name|latest> --yes  # destructive: restore the database and the n8n data
```
Copy `./backups` **and** your `.env` (especially `N8N_ENCRYPTION_KEY`) to another machine regularly. A backup on the same disk is not a disaster-recovery plan.

## Smoke-test workflow
`workflows/smoke-test-webhook.json` is a small webhook workflow. Import and publish it with these commands:
```bash
sudo docker cp workflows/smoke-test-webhook.json n8n:/tmp/wf.json
sudo docker exec n8n n8n import:workflow --input=/tmp/wf.json
sudo docker exec n8n n8n publish:workflow --id=smoketest00000001 && sudo docker compose restart n8n
curl -k https://localhost:8443/webhook/smoke-test      # {"status":"ok","tz":"GMT+8 Asia/Manila"}
```
Delete the workflow in the n8n editor when you no longer need it.

## Going to production (real domain + Let's Encrypt)
1. Create a DNS A or AAAA record for `n8n.example.com` that points to the server IP, and open TCP ports 80 and 443 (and UDP 443).
2. In `.env`, set `N8N_HOST=n8n.example.com`, `WEBHOOK_URL=https://n8n.example.com/`, `HTTP_PORT=80`, and `HTTPS_PORT=443`.
3. In `caddy/Caddyfile`, delete the `tls internal` line, and set `email you@example.com` in the global block.
4. Run `sudo docker compose up -d`. Caddy obtains and renews the certificate automatically.

## These notes apply to this sandbox machine only
Docker was installed from Debian packages, and `dockerd` was started by hand because systemd is not available. `scripts/box-docker-setup.sh` restarts Docker and adds the iptables allow rule again if this machine is rebuilt or rebooted.

## Layout
```
docker-compose.yml  .env(.example)  .gitignore  README.md
caddy/Caddyfile     backup/{Dockerfile,entrypoint.sh}
scripts/{backup,restore,test-restore,verify,generate-env,lib,box-docker-setup}.sh
startN8Nserver.cmd  stopN8Nserver.cmd  scripts/generate-env.cmd
workflows/  backups/  docs/  test-evidence/
```
