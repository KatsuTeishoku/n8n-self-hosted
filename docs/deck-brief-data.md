# Deck Brief Data — Self-Hosted n8n on Docker (reverse proxy + automated backups)

Source of truth for the slide deck. All figures come from the live stack on the sandbox box, measured 13 Dec 2026 (Asia/Manila). No secrets are included.

## Project
- Name: Self-Hosted n8n — Docker, Caddy reverse proxy, PostgreSQL, automated backups
- Path: /workspace/n8n-self-hosted
- Documentation: /workspace/n8n-self-hosted/docs/Self-Hosted-n8n-Docker-Documentation.pdf (18 pages, A4)
- Bundle: /workspace/n8n-self-hosted.zip
- Owner: Jhaycee Anthony Acain
- Cost: $0 software (n8n fair-code self-hosted, PostgreSQL, Caddy, Alpine — all free/open source)

## Architecture
- 4 containers: postgres (PostgreSQL 16.16 Alpine), n8n (3.5.6, n8nio/n8n:latest), caddy (Caddy 2.11.9), backup (cron sidecar built from postgres:16-alpine + tzdata)
- Networks: db_net (internal: true — postgres, n8n, backup) and proxy_net (caddy, n8n)
- Flow: Browser/webhook -> HTTPS :8443 -> Caddy (TLS + security headers) -> n8n:5678 -> PostgreSQL:5432; backup sidecar -> pg_dump + n8n data archive -> ./backups
- Host ports: 8443 (HTTPS), 8080 (HTTP -> 301 to HTTPS). PostgreSQL and n8n publish no host ports.
- Local URL: https://localhost:8443
- Volumes: postgres_data, n8n_data, caddy_data, caddy_config
- Backups: daily 02:30 Asia/Manila (cron "30 2 * * *"), retention newest 7 sets, SHA-256 checksums, atomic publish
- Scripts: backup.sh, restore.sh, test-restore.sh, verify.sh (44 checks), benchmark.sh, generate-env.sh, box-docker-setup.sh

## Security highlights
- Internal-only DB network; only Caddy exposed; no-new-privileges on all services; cap_drop ALL on n8n and Caddy
- TLS via Caddy (tls internal locally; Let's Encrypt on a real domain); HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy; Server header hidden
- Secrets generated with openssl rand, .env mode 600, git-ignored; backups root-only (mode 600)
- Execution pruning: EXECUTIONS_DATA_PRUNE=true, MAX_AGE=168 h; N8N_PROXY_HOPS=1; TZ Asia/Manila

## Verified functional results
- docker compose ps: 4/4 containers Up and healthy
- scripts/verify.sh: 44 passed, 0 failed (re-confirmed after benchmarking)
- /healthz via HTTPS proxy: {"status":"ok"}
- PostgreSQL: 200 tables, 397 migrations
- Restore test into temporary DB: tables live=200 restored=200, migrations 397=397, PASSED
- Real destructive restore round-trip with a marker row: row recovered, n8n healthy
- Published webhook through TLS proxy: {"status":"ok","tz":"GMT+8 Asia/Manila"}
- Tamper test: corrupted dump rejected by restore.sh before any change
- Cron fired on its own (tested with every-minute schedule, then reverted); retention pruned correctly

## Benchmark results (scripts/benchmark.sh, 2026-12-13 03:19 Asia/Manila)

### Container resources (docker stats --no-stream, idle)
| Container | CPU | Memory | Memory % | PIDs |
|---|---|---|---|---|
| n8n | 0.11% | 400.2 MiB / 15.63 GiB | 2.50% | 29 |
| n8n-postgres | 0.53% | 78.39 MiB / 15.63 GiB | 0.49% | 8 |
| n8n-caddy | 0.00% | 16.39 MiB / 15.63 GiB | 0.10% | 13 |
| n8n-backup | 0.00% | 2.445 MiB / 15.63 GiB | 0.02% | 1 |
| Total | < 1% | ~497 MiB | ~3.1% | |

### Latency (ms, 20 sequential requests each, same host, via Caddy; 0 failed requests)
| Endpoint | min | p50 | p95 | mean | max |
|---|---|---|---|---|---|
| HTTPS /healthz | 3.68 | 4.13 | 4.74 | 4.23 | 6.42 |
| HTTP :8080 -> HTTPS redirect | 0.32 | 0.43 | 0.56 | 0.43 | 0.66 |
| HTTPS published webhook | 22.51 | 23.63 | 30.63 | 24.79 | 36.50 |
| HTTPS editor page / | 6.21 | 7.00 | 13.78 | 8.07 | 19.19 |

### Backup / restore
| Metric | Value |
|---|---|
| Backup execution time | 0.45 s |
| n8n_db.sql.gz | 136 KB (135,730 bytes) |
| n8n_data.tar.gz | 28 KB (26,511 bytes) |
| Total backup set | 176 KB |
| Temporary-DB restore test | 2.50 s (PASSED) |
| 7 retained sets (estimate) | ~1.2 MB |

## Findings
1. Whole stack ~497 MiB RAM idle; n8n is ~80% of that.
2. /healthz p50 4.13 ms, p95 4.74 ms; redirect p50 0.43 ms; zero failed requests.
3. Webhook p50 23.63 ms — about 5.7x /healthz, because it runs a workflow and writes an execution record.
4. Backup 0.45 s, 176 KB per set; restore test 2.50 s.
5. verify.sh still 44/44 after benchmarking.

## Interpretation
- Proxy/TLS overhead is small; latency stays single-digit ms for health and editor paths.
- Webhook cost is dominated by workflow execution + DB write; pruning (7 days) keeps DB and dumps small.
- 1–2 GB VPS is a realistic minimum; 4 GB gives headroom.
- Backup/restore times reflect a small fresh dataset and will grow with history.
- Caveats: single host, loopback client, sequential, near-idle, one run; not internet latency or concurrency limits; percentiles from 20 samples are indicative.

## Practical usage
- Hosting AI agents: n8n AI Agent workflows with credentials kept on own infrastructure.
- Business automations: scheduled reports, inventory sync, invoice reminders, POS/order notifications (Manila timezone).
- Client webhooks: TLS-protected /webhook endpoints for forms, payments, chat bots.
- Personal productivity: email triage, digests, notifications.
- Portfolio / interview showcase: Docker, isolation, TLS proxy, secrets, backup/restore drills, automated verification — all backed by scripts and evidence.

## Pros
- $0 software cost; full data ownership; security by default (isolation, TLS, headers, secrets, least privilege); built-in checksummed scheduled backups with verified restore; repeatable one-file Compose + verify.sh audit; lightweight (~497 MiB).

## Cons
- Self-maintenance burden (updates, patching, disk, monitoring); operational knowledge required; losing N8N_ENCRYPTION_KEY makes credentials unreadable; no built-in monitoring/alerting.

## Limitations
- Single-node single point of failure.
- Local TLS uses tls internal -> browser warning until domain/DNS attached.
- n8n uses moving latest tag -> pin versions.
- Backups on same disk -> not protection against disk loss.
- Benchmarks local and low-load.
- Sandbox specifics: dockerd started manually, iptables bridge rule (scripts/box-docker-setup.sh).

## Potential and next steps
1. Custom domain + Let's Encrypt (low effort).
2. Pin image versions; upgrade/rollback procedure (low).
3. Off-site encrypted backups to S3-compatible / Backblaze B2 / R2 via restic or rclone (medium).
4. Monitoring: Uptime Kuma; Prometheus + Grafana (medium).
5. n8n queue mode with Redis + workers (medium–high).
6. Host the AI Agent + MCP project on top of this stack (medium).
7. Scheduled verify.sh / benchmark.sh audits (low).
Success criteria: valid public HTTPS certificate, off-site backup restored on another machine, uptime monitor alerting.

## Suggested slide outline
1. Title  2. Problem & goals  3. Architecture diagram  4. Components & structure  5. Security hardening  6. Backup & restore workflow  7. Live verification results (44/44)  8. Benchmark results with charts (resources + latency)  9. Findings & interpretation  10. Practical usage  11. Pros / cons / limitations  12. Potential & next steps  13. How to verify / demo
