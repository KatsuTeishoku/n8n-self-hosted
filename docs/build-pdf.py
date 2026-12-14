import html, re, subprocess, os
ROOT='/workspace/n8n-self-hosted'
def ev(name):
    t=open(f'{ROOT}/test-evidence/{name}').read()
    t=re.sub(r'\x1b\[[0-9;]*m','',t)
    return html.escape(t.strip('\n'))
verify=ev('verify-final.txt')
extra=ev('extra-tests.txt')

svg='''
<svg viewBox="0 0 880 400" xmlns="http://www.w3.org/2000/svg" font-family="DejaVu Sans, Arial, sans-serif">
 <defs>
  <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker>
 </defs>
 <rect x="160" y="62" width="310" height="268" rx="14" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5" stroke-dasharray="6 4"/>
 <text x="172" y="82" font-size="12" font-weight="700" fill="#1d4ed8">proxy_net (bridge)</text>
 <rect x="320" y="104" width="550" height="262" rx="14" fill="#fef2f2" fill-opacity="0.65" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>
 <text x="858" y="124" font-size="12" font-weight="700" fill="#b91c1c" text-anchor="end">db_net (internal: true - no internet, no host access)</text>

 <rect x="10" y="150" width="120" height="70" rx="10" fill="#f1f5f9" stroke="#64748b" stroke-width="1.5"/>
 <text x="70" y="180" font-size="13" font-weight="700" text-anchor="middle" fill="#0f172a">Browser /</text>
 <text x="70" y="198" font-size="13" font-weight="700" text-anchor="middle" fill="#0f172a">Webhook caller</text>

 <rect x="340" y="8" width="120" height="38" rx="19" fill="#f1f5f9" stroke="#64748b" stroke-width="1.5"/>
 <text x="400" y="31" font-size="12" font-weight="700" text-anchor="middle" fill="#0f172a">Internet / APIs</text>

 <rect x="175" y="150" width="120" height="70" rx="10" fill="#dbeafe" stroke="#2563eb" stroke-width="2"/>
 <text x="235" y="178" font-size="14" font-weight="700" text-anchor="middle" fill="#1e3a8a">Caddy 2</text>
 <text x="235" y="196" font-size="10.5" text-anchor="middle" fill="#1e3a8a">TLS + sec. headers</text>
 <text x="235" y="210" font-size="10.5" text-anchor="middle" fill="#1e3a8a">:8443 / :8080</text>

 <rect x="340" y="150" width="120" height="70" rx="10" fill="#fee2e2" stroke="#dc2626" stroke-width="2"/>
 <text x="400" y="178" font-size="14" font-weight="700" text-anchor="middle" fill="#7f1d1d">n8n</text>
 <text x="400" y="196" font-size="10.5" text-anchor="middle" fill="#7f1d1d">workflows, :5678</text>
 <text x="400" y="210" font-size="10.5" text-anchor="middle" fill="#7f1d1d">TZ Asia/Manila</text>

 <rect x="540" y="146" width="130" height="64" rx="10" fill="#dcfce7" stroke="#16a34a" stroke-width="2"/>
 <text x="605" y="173" font-size="14" font-weight="700" text-anchor="middle" fill="#14532d">PostgreSQL 16</text>
 <text x="605" y="192" font-size="10.5" text-anchor="middle" fill="#14532d">:5432 (internal)</text>

 <rect x="540" y="272" width="130" height="64" rx="10" fill="#fef9c3" stroke="#ca8a04" stroke-width="2"/>
 <text x="605" y="299" font-size="14" font-weight="700" text-anchor="middle" fill="#713f12">Backup sidecar</text>
 <text x="605" y="318" font-size="10.5" text-anchor="middle" fill="#713f12">cron 02:30 daily</text>

 <rect x="340" y="268" width="120" height="38" rx="8" fill="#fff" stroke="#94a3b8"/>
 <text x="400" y="291" font-size="11.5" text-anchor="middle" fill="#334155">vol: n8n_data</text>
 <rect x="725" y="160" width="130" height="38" rx="8" fill="#fff" stroke="#94a3b8"/>
 <text x="790" y="183" font-size="11.5" text-anchor="middle" fill="#334155">vol: postgres_data</text>
 <rect x="725" y="285" width="130" height="38" rx="8" fill="#fff" stroke="#94a3b8"/>
 <text x="790" y="308" font-size="11.5" text-anchor="middle" fill="#334155">host: ./backups</text>

 <g stroke="#334155" stroke-width="1.8" fill="none" marker-end="url(#ar)">
  <path d="M130,185 L173,185"/>
  <path d="M295,185 L338,185"/>
  <path d="M460,180 L538,180"/>
  <path d="M605,270 L605,212"/>
  <path d="M400,148 L400,48"/>
  <path d="M670,179 L723,179"/>
  <path d="M670,304 L723,304"/>
  <path d="M400,220 L400,266" stroke-dasharray="3 3"/>
 </g>
 <path d="M538,314 L462,292" stroke="#334155" stroke-width="1.8" stroke-dasharray="5 4" fill="none" marker-end="url(#ar)"/>
 <g font-size="10.5" fill="#334155">
  <text x="70" y="240" text-anchor="middle">HTTPS</text>
  <text x="316" y="176" text-anchor="middle">HTTP</text>
  <text x="499" y="170" text-anchor="middle">SQL</text>
  <text x="614" y="246">pg_dump</text>
  <text x="408" y="100">outbound</text>
  <text x="495" y="322" text-anchor="middle">tar (ro)</text>
 </g>
 <text x="440" y="392" font-size="11" fill="#475569" text-anchor="middle">Only Caddy publishes host ports. n8n bridges proxy_net (inbound from Caddy + outbound internet) and db_net (database).</text>
</svg>'''

def table(head, rows):
    h=''.join('<th>%s</th>'%c for c in head)
    b=''.join('<tr>'+''.join('<td>%s</td>'%c for c in r)+'</tr>' for r in rows)
    return '<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'%(h,b)

css='''
@page { size: A4; margin: 16mm 15mm 18mm 15mm; @bottom-center { content: "Self-Hosted n8n on Docker  -  page " counter(page); font-size: 8pt; color: #64748b; } }
@page :first { margin: 0; @bottom-center { content: none; } }
* { box-sizing: border-box; }
body { font-family: "Inter","Segoe UI","DejaVu Sans",Arial,sans-serif; font-size: 9.6pt; line-height: 1.5; color: #0f172a; margin:0; }
.cover { height: 297mm; width: 210mm; padding: 34mm 22mm 20mm 22mm; background: linear-gradient(160deg,#0f172a 0%,#1e293b 55%,#ea4b71 160%); color:#fff; page-break-after: always; position:relative; }
.cover .tag { letter-spacing: 2px; font-size: 9pt; color:#fda4af; text-transform: uppercase; font-weight:700; }
.cover h1 { font-size: 34pt; line-height:1.1; margin: 10mm 0 5mm 0; font-weight: 800; }
.cover p.sub { font-size: 13pt; color:#cbd5e1; max-width: 150mm; }
.cover .meta { position:absolute; left:22mm; right:22mm; bottom:22mm; display:flex; gap:6mm; flex-wrap:wrap; }
.cover .pill { background: rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.25); border-radius: 8px; padding: 3mm 4mm; font-size: 9pt; min-width: 38mm; }
.cover .pill b { display:block; font-size: 8pt; color:#fda4af; text-transform:uppercase; letter-spacing:1px; }
h2 { font-size: 16pt; margin: 0 0 4mm 0; padding-bottom: 2mm; border-bottom: 2.5px solid #ea4b71; color:#0f172a; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 5mm 0 2mm 0; color:#be123c; page-break-after: avoid; }
section { page-break-before: always; }
section.first { page-break-before: auto; }
p { margin: 0 0 2.5mm 0; }
code { font-family: "DejaVu Sans Mono","Consolas",monospace; font-size: 8.4pt; background:#f1f5f9; padding: 0.3mm 1.2mm; border-radius: 3px; color:#9f1239; }
pre { font-family: "DejaVu Sans Mono","Consolas",monospace; font-size: 7.6pt; line-height:1.35; background:#0f172a; color:#e2e8f0; padding: 3.5mm 4mm; border-radius: 6px; margin: 2mm 0 4mm 0; white-space: pre-wrap; word-break: break-word; }
pre.light { background:#f8fafc; color:#0f172a; border:1px solid #e2e8f0; }
table { border-collapse: collapse; width:100%; margin: 2mm 0 4mm 0; font-size: 8.6pt; }
th { background:#0f172a; color:#fff; text-align:left; padding: 1.8mm 2.4mm; font-weight:600; }
td { padding: 1.6mm 2.4mm; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
tr { page-break-inside: avoid; }
tbody tr:nth-child(even) td { background:#f8fafc; }
.note { border-left: 4px solid #ea4b71; background:#fff1f2; padding: 2.5mm 4mm; border-radius: 0 6px 6px 0; margin: 3mm 0 4mm 0; }
.ok { color:#15803d; font-weight:700; }
.diagram { border:1px solid #e2e8f0; border-radius:10px; padding:3mm; margin: 3mm 0 4mm 0; background:#fff; }
.diagram svg { width:100%; height:auto; display:block; }
.stats { display:flex; gap:3mm; margin: 2mm 0 4mm 0; }
.stat { flex:1; border:1px solid #e2e8f0; border-radius:8px; padding:3mm; text-align:center; }
.stat b { display:block; font-size: 17pt; color:#be123c; }
.stat span { font-size: 8pt; color:#475569; }
ul, ol { margin: 0 0 3mm 5mm; padding-left: 4mm; } li { margin-bottom: 1mm; }
'''

body=[]
body.append('''
<div class="cover">
 <div class="tag">DevOps / Automation Infrastructure</div>
 <h1>Self-Hosted n8n<br>on Docker</h1>
 <p class="sub">Production-style, 100% free stack: PostgreSQL 16, Caddy 2 reverse proxy with TLS and security headers, and automated verified backups. Built, tested and documented on a live Docker host.</p>
 <div class="meta">
  <div class="pill"><b>Prepared for</b>Jhaycee Anthony Acain</div>
  <div class="pill"><b>Date</b>13 Dec 2026 (Asia/Manila)</div>
  <div class="pill"><b>n8n</b>3.5.6 (n8nio/n8n:latest)</div>
  <div class="pill"><b>Stack</b>Docker 26.1 + Compose 2.26</div>
  <div class="pill"><b>Project</b>/workspace/n8n-self-hosted</div>
 </div>
</div>''')

body.append('<section class="first"><h2>1. Architecture &amp; System Overview</h2>'
 '<p>Four containers on two Docker networks. Browsers and webhook callers only ever talk to <b>Caddy</b>, which terminates TLS, adds security headers and forwards to <b>n8n</b>. n8n stores everything in <b>PostgreSQL</b>, which lives on an <i>internal-only</i> network with no route to the host or the internet. A <b>backup sidecar</b> on the same internal network runs a daily cron job that produces checksummed, restorable backups.</p>'
 '<div class="diagram">'+svg+'</div>'
 '<h3>Request flow</h3><ol>'
 '<li>Client connects to <code>https://localhost:8443</code> (or <code>http://localhost:8080</code>, which is redirected to HTTPS).</li>'
 '<li>Caddy terminates TLS (<code>tls internal</code> locally), applies security headers, hides the <code>Server</code> header and reverse-proxies to <code>n8n:5678</code>. WebSockets work natively; <code>flush_interval -1</code> keeps SSE/streaming unbuffered.</li>'
 '<li>n8n trusts exactly one proxy hop (<code>N8N_PROXY_HOPS=1</code>) so client IPs and the HTTPS scheme are read correctly, and builds webhook URLs from <code>WEBHOOK_URL</code>.</li>'
 '<li>n8n reads/writes workflows, credentials (encrypted with <code>N8N_ENCRYPTION_KEY</code>) and execution history in PostgreSQL.</li></ol>'
 +table(['Service','Image','Role','Networks','Host ports'],[
 ['<code>postgres</code>','postgres:16-alpine (16.16)','Primary datastore, volume <code>postgres_data</code>','db_net','none'],
 ['<code>n8n</code>','n8nio/n8n:latest (3.5.6)','Workflow engine / editor / webhooks','db_net, proxy_net','none'],
 ['<code>caddy</code>','caddy:2-alpine (2.11.9)','TLS termination, headers, reverse proxy','proxy_net','8443 (HTTPS), 8080 (HTTP)'],
 ['<code>backup</code>','local build from postgres:16-alpine + tzdata','Cron + pg_dump + tar + SHA-256 + retention','db_net','none']])
 +'</section>')

body.append('<section><h2>2. Project Structure &amp; Component Breakdown</h2><pre class="light">/workspace/n8n-self-hosted\n+-- docker-compose.yml        4 services, 2 networks, 4 named volumes\n+-- .env                      generated secrets, chmod 600 (git-ignored)\n+-- .env.example              safe placeholders, fully commented\n+-- .gitignore                excludes .env, backups/, logs\n+-- README.md                 quick start + verification commands\n+-- caddy/Caddyfile           TLS, headers, reverse proxy, HTTP-&gt;HTTPS redirect\n+-- backup/\n|   +-- Dockerfile            postgres:16-alpine + tzdata\n|   +-- entrypoint.sh         writes crontab from BACKUP_CRON, runs crond\n+-- scripts/\n|   +-- generate-env.sh       creates .env with random secrets (never overwrites)\n|   +-- backup.sh             pg_dump + data archive + SHA-256 + retention\n|   +-- restore.sh            checksum-verified, destructive restore (--yes)\n|   +-- test-restore.sh       non-destructive restore into a temp database\n|   +-- verify.sh             44-check end-to-end verification\n|   +-- benchmark.sh          latency, resources, backup/restore benchmark\n|   +-- lib.sh                shared helpers (docker/sudo detection)\n|   +-- box-docker-setup.sh   sandbox-only: start dockerd + iptables allow rule\n+-- workflows/smoke-test-webhook.json   webhook smoke-test workflow\n+-- backups/                  &lt;YYYYMMDD-HHMMSS&gt;/ sets + "latest" symlink (root-only)\n+-- docs/                     this PDF + build-pdf.py (its generator)\n+-- test-evidence/            raw output of every verification run</pre>'
 +table(['Component','What it does and why'],[
 ['<b>docker-compose.yml</b>','Declares the stack. Health-gated start order: postgres &rarr; n8n &rarr; caddy; backup waits for postgres. Every service has <code>restart: unless-stopped</code> and a healthcheck.'],
 ['<b>Caddyfile</b>','One site block driven by <code>N8N_HOST</code>. Local certificates come from Caddy\'s internal CA; switching to a real domain only requires deleting <code>tls internal</code>. A dedicated HTTP block redirects to HTTPS while preserving the non-standard local port.'],
 ['<b>backup sidecar</b>','Alpine image with <code>pg_dump</code>, <code>psql</code>, busybox <code>crond</code>, <code>tar</code> and <code>sha256sum</code>. Mounts n8n_data <b>read-only</b>, <code>./scripts</code> read-only and <code>./backups</code> read-write. Same <code>backup.sh</code> runs from cron and by hand (the host wrapper re-executes it inside the sidecar).'],
 ['<b>restore.sh / test-restore.sh</b>','restore.sh verifies checksums first, stops n8n+Caddy, recreates the database, loads the dump, restores the data volume and restarts. test-restore.sh proves restorability without touching the live DB.'],
 ['<b>verify.sh</b>','Exit code 0 only if all checks pass; usable in CI or monitoring. <code>--skip-restore-test</code> for a fast run.']])
 +'</section>')

body.append('<section><h2>3. Security &amp; Production Hardening</h2>'+table(['Control','Implementation','How it was verified'],[
 ['Network isolation','PostgreSQL and the backup sidecar sit on <code>db_net</code> (<code>internal: true</code>): no internet, no host route. n8n and PostgreSQL publish <b>no</b> host ports; only Caddy does.','verify.sh &sect;2: internal flag, <code>docker port</code> empty, nothing listening on 5432/5678; wget from the sidecar to the internet fails ("bad address").'],
 ['TLS','Caddy terminates TLS 1.2/1.3 with HTTP/2 and HTTP/3. Local: <code>tls internal</code>. Production: automatic Let\'s Encrypt issuance and renewal.','Certificate issuer checked as Caddy Local Authority; HTTPS answers HTTP/2 200.'],
 ['Security headers','HSTS (1 year, includeSubDomains), <code>X-Content-Type-Options: nosniff</code>, <code>X-Frame-Options: SAMEORIGIN</code>, <code>Referrer-Policy: strict-origin-when-cross-origin</code>, <code>Permissions-Policy</code> (camera, mic, geolocation, payment, usb off); <code>Server</code> header removed. n8n adds its own CSP.','5 header checks + Server-hidden check pass.'],
 ['HTTP&rarr;HTTPS','Explicit 301 redirect that keeps the port.','<code>http://localhost:8080/x?y=1</code> &rarr; <code>https://localhost:8443/x?y=1</code>.'],
 ['Secrets','<code>.env</code> generated with <code>openssl rand</code> (24-byte DB password, 32-byte encryption key), mode 600, git-ignored. Compose refuses to start if a required secret is missing. Backups are root-only (umask 077) because they contain the n8n config.','File mode inspected; secrets appear nowhere in this document or the test evidence.'],
 ['Least privilege','<code>no-new-privileges:true</code> on all services; n8n and Caddy run with <code>cap_drop: ALL</code> (Caddy re-adds only NET_BIND_SERVICE); n8n runs as non-root <code>node</code>; backup mounts n8n data read-only; code nodes cannot read env vars (<code>N8N_BLOCK_ENV_ACCESS_IN_NODE</code>).','All four services healthy with these restrictions applied.'],
 ['Data minimisation','<code>EXECUTIONS_DATA_PRUNE=true</code>, <code>EXECUTIONS_DATA_MAX_AGE=168</code> (7 days), max 50,000 executions; telemetry, version-check and personalisation prompts disabled.','Env values asserted inside the running container.'],
 ['Proxy trust','<code>N8N_PROXY_HOPS=1</code> (exactly one trusted proxy) and <code>N8N_SECURE_COOKIE=true</code>.','Env asserted; editor reachable over HTTPS.'],
 ['Resilience','Healthchecks on every service, <code>restart: unless-stopped</code>, atomic backups (temp dir then rename), checksum-gated restores.','Tamper test: a corrupted dump is rejected before anything is changed.']])
 +'<div class="note"><b>Production notes.</b> Pin <code>n8nio/n8n</code> to an explicit version tag instead of <code>latest</code> and upgrade deliberately; keep an off-box copy of <code>.env</code> and <code>./backups</code>; run a host firewall allowing only 80/443/SSH; protect the n8n owner account with a strong password and 2FA.</div></section>')

body.append('<section><h2>4. Configuration &amp; Environment Variables</h2><p><code>.env.example</code> ships with placeholders only. <code>scripts/generate-env.sh</code> fills the secrets with random values and sets mode 600.</p>'
 +table(['Variable (.env)','Example / placeholder','Purpose'],[
 ['POSTGRES_DB / POSTGRES_USER','n8n / n8n','Database name and role'],
 ['POSTGRES_PASSWORD','CHANGE_ME_strong_random_password','Database password (generated: 48 hex chars)'],
 ['N8N_ENCRYPTION_KEY','CHANGE_ME_64_hex_chars','Encrypts stored credentials. <b>Back it up</b>: losing it makes credentials unrecoverable'],
 ['N8N_HOST','localhost','Public host name (also Caddy site address)'],
 ['WEBHOOK_URL','https://localhost:8443/','Base URL n8n advertises for webhooks / editor'],
 ['HTTP_PORT / HTTPS_PORT','8080 / 8443','Host and container ports for Caddy (80 / 443 in production)'],
 ['TZ / GENERIC_TIMEZONE','Asia/Manila','Container time zone and n8n scheduling time zone'],
 ['BACKUP_CRON','"30 2 * * *"','Backup schedule (cron syntax, evaluated in TZ; keep the quotes)'],
 ['BACKUP_RETENTION','7','Number of newest backup sets to keep']])
 +'<h3>n8n environment set by docker-compose.yml</h3>'
 +table(['Setting','Value','Why'],[
 ['DB_TYPE / DB_POSTGRESDB_*','postgresdb, host <code>postgres</code>, port 5432','Use PostgreSQL instead of SQLite'],
 ['N8N_PROTOCOL / N8N_PORT','https / 5678','Correct URLs behind TLS proxy'],
 ['N8N_PROXY_HOPS','1','Trust one proxy (Caddy)'],
 ['N8N_SECURE_COOKIE','true','Cookies only over HTTPS'],
 ['GENERIC_TIMEZONE, TZ','Asia/Manila','Schedules and logs in local time'],
 ['EXECUTIONS_DATA_PRUNE / _MAX_AGE','true / 168 (hours)','Automatic cleanup after 7 days'],
 ['EXECUTIONS_DATA_PRUNE_MAX_COUNT','50000','Hard cap on stored executions'],
 ['N8N_RUNNERS_ENABLED','true','Code nodes run in isolated task runners'],
 ['N8N_BLOCK_ENV_ACCESS_IN_NODE','true','Workflows cannot read container env (secrets)'],
 ['N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS','true','Config file kept at mode 600'],
 ['N8N_DIAGNOSTICS_ENABLED, N8N_VERSION_NOTIFICATIONS_ENABLED','false','No telemetry / phone-home']])
 +'<h3>Caddy configuration (excerpt)</h3><pre class="light">{$N8N_HOST:localhost} {\n    tls internal                      # PRODUCTION: delete this line -> automatic Let\'s Encrypt\n    encode zstd gzip\n    header { Strict-Transport-Security "max-age=31536000; includeSubDomains"\n             X-Content-Type-Options "nosniff"   X-Frame-Options "SAMEORIGIN"\n             Referrer-Policy "strict-origin-when-cross-origin"\n             Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=(), usb=()"\n             -Server }\n    reverse_proxy n8n:5678 { flush_interval -1  health_uri /healthz  health_interval 15s }\n}</pre></section>')

body.append('<section><h2>5. Automated Backup &amp; Restore Workflow</h2>'
 +table(['Item','Value'],[
 ['Scheduler','busybox <code>crond</code> inside the <code>n8n-backup</code> sidecar; crontab generated at start from <code>BACKUP_CRON</code>'],
 ['Schedule','Daily at <b>02:30 Asia/Manila</b> (<code>30 2 * * *</code>); output goes to the container log'],
 ['Retention','Newest <b>7</b> sets kept; older sets deleted after each successful backup'],
 ['Location','<code>./backups/&lt;YYYYMMDD-HHMMSS&gt;/</code> plus a <code>latest</code> symlink; root-only permissions'],
 ['Each set contains','<code>n8n_db.sql.gz</code> (pg_dump, no owner/ACL), <code>n8n_data.tar.gz</code> (n8n config volume), <code>manifest.txt</code> (time, DB, PG version, table count), <code>SHA256SUMS</code>'],
 ['Integrity','Both archives are test-read (<code>gzip -t</code>) and checksummed immediately; the set is published by atomic rename so a half-written backup never appears']])
 +'<h3>Backup procedure (backup.sh)</h3><ol><li>Create <code>.tmp-&lt;stamp&gt;</code>, dump PostgreSQL through gzip, archive <code>/n8n-data</code>.</li><li>Write manifest, compute and immediately re-verify SHA-256 sums.</li><li>Rename to final name, update <code>latest</code>, prune beyond retention.</li></ol>'
 +'<h3>Restore procedure</h3><pre class="light"># 1. dry run - verifies checksums only, changes nothing\n./scripts/restore.sh latest\n# 2. real restore (replaces live DB + n8n data)\n./scripts/restore.sh 20261213-025434 --yes\n# internally: sha256sum -c  ->  stop caddy+n8n  ->  DROP/CREATE DATABASE  ->  gunzip | psql\n#             -> wipe + untar n8n data volume  ->  start n8n + caddy\n./scripts/verify.sh   # confirm</pre>'
 +'<h3>Restore without risk (test-restore.sh)</h3><p>Creates a temporary database, loads the latest dump, compares table and migration counts with the live database, then drops it. <code>verify.sh</code> runs this every time.</p>'
 +'<div class="note"><b>Disaster recovery:</b> backups on the same disk do not protect against disk loss. Regularly copy <code>./backups</code> and <code>.env</code> (with the encryption key) to another machine or storage. Without <code>N8N_ENCRYPTION_KEY</code>, restored credentials cannot be decrypted.</div></section>')

body.append('<section><h2>6. Live Verification &amp; Test Results</h2>'
 '<p>All results below were produced on this box on 13 Dec 2026 (Asia/Manila), against the running stack. <span class="ok">Final automated run: 44 passed, 0 failed.</span></p>'
 '<div class="stats"><div class="stat"><b>4/4</b><span>containers healthy</span></div><div class="stat"><b>44/44</b><span>verify.sh checks</span></div><div class="stat"><b>200</b><span>DB tables / 397 migrations</span></div><div class="stat"><b>OK</b><span>real restore round-trip</span></div></div>'
 '<h3>Environment</h3>'+table(['Item','Value'],[
 ['Host','Debian 13 (trixie) VM, 15.6 GiB RAM, 114 GB free disk'],
 ['Docker','Engine 26.1.5, Compose 2.26.1 (installed from Debian packages; daemon started manually, no systemd)'],
 ['Images','n8n 3.5.6, PostgreSQL 16.16, Caddy 2.11.9'],
 ['Idle resource use','n8n ~384 MiB, PostgreSQL ~83 MiB, Caddy ~14 MiB, backup ~1 MiB; CPU &lt; 1%'],
 ['Host ports','8443 (HTTPS), 8080 (HTTP) - confirmed free beforehand']])
 +'<h3>Automated end-to-end verification (scripts/verify.sh)</h3><pre>'+verify+'</pre></section>')

body.append('<section class="first"><h3>Additional tests: cron, retention, tamper, destructive restore</h3>'
 '<p>The cron schedule was temporarily set to every minute to prove the scheduler fires on its own, then reverted to <code>30 2 * * *</code>. Retention was exercised with a limit of 2. A deliberately corrupted copy of a dump was rejected by <code>restore.sh</code> before any change. Finally a marker row was inserted, backed up, deleted (simulated data loss) and recovered by a real <code>restore.sh --yes</code>.</p><pre>'+extra+'</pre>'
 '<h3>Smoke-test workflow through the full chain</h3><p>An imported and published webhook workflow answered through the Caddy TLS endpoint: <code>GET https://localhost:8443/webhook/smoke-test</code> returned <code>{"status":"ok","tz":"GMT+8 Asia/Manila"}</code>, proving <code>WEBHOOK_URL</code>, proxying, the database and the Manila time zone together. It is still installed and active (see README to remove it).</p></section>')

body.append('<section class="first"><h2 style="margin-top:6mm">Issues Encountered &amp; Resolutions</h2>'+table(['#','Issue','Resolution'],[
 ['1','Docker was not installed on the box.','Installed <code>docker.io</code> and <code>docker-compose</code> from Debian repositories; started <code>dockerd</code> manually (no systemd). hello-world ran successfully.'],
 ['2','Containers could not talk to each other (n8n: "database connection timeout"; pg_isready: no response).','The box has a legacy-iptables <code>FORWARD</code> policy of DROP that blocked Docker bridge traffic. Added two ACCEPT rules for bridge interfaces in <code>DOCKER-USER</code> (<code>scripts/box-docker-setup.sh</code>). Docker\'s own nft isolation rules still enforce the internal network. Sandbox-specific; not needed on a normal host.'],
 ['3','HTTP redirect pointed to <code>https://localhost/</code> (port lost).','Disabled Caddy auto-redirects and added an explicit redirect block that preserves <code>HTTPS_PORT</code>.'],
 ['4','Host-side <code>backup.sh</code> tried to run locally because the host also has <code>pg_dump</code>.','Detection now uses an explicit <code>IN_BACKUP_CONTAINER</code> variable set only in the sidecar.'],
 ['5','Sourcing <code>.env</code> in shell failed on the unquoted cron expression.','Quoted <code>BACKUP_CRON="30 2 * * *"</code> in <code>.env</code> and <code>.env.example</code>.'],
 ['6','First verify run: 41 passed / 2 failed (issue 5, plus the backup container still in its health start period).','Fixed and re-run; the first failing run is kept in <code>test-evidence/verify-run-1.txt</code> for transparency.'],
 ['7','Caddy logs "certutil not available" and UDP buffer warnings.','Harmless: the internal CA is not installed in a system trust store inside the container; browsers show a one-time warning for the local certificate.'],
 ['8','Backup files are owned by root with mode 600.','Intentional (they contain n8n config). Read them with <code>sudo</code> or through the sidecar; <code>verify.sh</code> does so automatically.']])
 +'<div class="note"><b>Persistence caveat (sandbox):</b> the stack restarts automatically only while <code>dockerd</code> is running. If the box is rebuilt or rebooted, run <code>scripts/box-docker-setup.sh</code> then <code>docker compose up -d</code>. Volumes live in <code>/var/lib/docker</code>.</div></section>')

body.append('<section><h2>7. How to Run This on Your Windows PC</h2>'
 '<p>You do not compile n8n. Docker pulls the official image <code>n8nio/n8n:latest</code>, and the editor is already inside it. On this PC, open <code>https://localhost:8443</code> after the stack is healthy.</p>'
 '<h3>A. What has to be running</h3><ul>'
 '<li><b>Docker Desktop</b> for Windows, engine started (the whale icon says Running). WSL 2 is the usual backend.</li>'
 '<li><b>Command Prompt</b>. Commands below are for <code>cmd.exe</code>.</li>'
 '<li>The folder that contains <code>docker-compose.yml</code>:</li></ul>'
 '<pre class="light">F:\\Lenovo Slim 5i Pro - Jhaycee\\USC MS CPE-A2\\Work Files\\Projects\\n8n\\1. Self-hosted-n8n-Docker\\n8n-self-hosted</pre>'
 '<p>Open that folder in File Explorer. Click the address bar, type <code>cmd</code>, and press Enter. Command Prompt then starts already inside <code>n8n-self-hosted</code>. Every command below assumes that window.</p>'
 '<h3>B. Generate .env (do this once)</h3>'
 '<p>Skip this if <code>.env</code> already exists. In Command Prompt, run:</p>'
 '<pre class="light">scripts\\generate-env.cmd</pre>'
 '<p>That script refuses to overwrite an existing <code>.env</code>. It does these steps:</p><ol>'
 '<li><b>Read the template.</b> It reads <code>.env.example</code> in this folder.</li>'
 '<li><b>Database password.</b> It builds <code>POSTGRES_PASSWORD</code> from 48 random hex characters.</li>'
 '<li><b>Encryption key.</b> It builds <code>N8N_ENCRYPTION_KEY</code> from 64 random hex characters.</li>'
 '<li><b>Write .env.</b> It saves both values into <code>.env</code> and leaves the other settings, including the backup schedule, unchanged.</li>'
 '<li><b>Save the key.</b> The window prints <code>N8N_ENCRYPTION_KEY=...</code>. Copy that value somewhere safe. Without it, stored credentials cannot be decrypted.</li></ol>'
 '<p>In Git Bash, <code>./scripts/generate-env.sh</code> does the same thing.</p>'
 '<h3>C. Start the stack and open the n8n UI</h3>'
 '<pre class="light">docker compose up -d --build\ndocker compose ps</pre>'
 '<p>Wait until <code>postgres</code>, <code>n8n</code>, <code>caddy</code>, and <code>backup</code> are <b>healthy</b>. The first start downloads images and can take several minutes. n8n allows about 40 seconds before its health check passes.</p>'
 '<p>Open <code>https://localhost:8443</code>. The browser warns about Caddy\'s local certificate (<code>tls internal</code>). Continue, then create the owner account. That page is the n8n editor. <code>http://localhost:8080</code> only redirects to HTTPS. PostgreSQL (5432) and n8n (5678) are not published on this PC.</p>'
 '<pre class="light">curl.exe -k https://localhost:8443/healthz\n# {"status":"ok"}</pre>'
 '<h3>D. Everyday commands</h3><p>Same folder, Docker Desktop running.</p>'
 '<pre class="light">docker compose ps                  # status of all 4 services\n'
 'docker compose logs -f n8n         # live logs (Ctrl+C to stop)\n'
 'docker compose restart n8n\n'
 'docker compose down                # stop; workflows and the database stay\n'
 'docker compose pull                # upgrade images (back up first)\n'
 'docker compose up -d</pre>'
 '<div class="note"><b>Do not run</b> <code>docker compose down -v</code> unless you mean to delete the database and every workflow. The <code>-v</code> flag removes the Docker volumes.</div>'
 '<h3>E. Optional shell scripts</h3>'
 '<p><code>verify.sh</code>, <code>backup.sh</code>, <code>restore.sh</code>, and <code>benchmark.sh</code> are bash scripts. Run them from Git Bash or WSL in this folder. Command Prompt cannot run them. You do not need them to open the UI. A check on this PC on 14 Dec 2026 passed 44/44.</p>'
 '<h3>F. Switch to a real domain with automatic Let\'s Encrypt</h3><ol>'
 '<li><b>DNS:</b> create an A (and AAAA) record, e.g. <code>n8n.example.com</code>, pointing to the server\'s public IP.</li>'
 '<li><b>Firewall / router:</b> allow inbound TCP 80 and 443 (and UDP 443 for HTTP/3). Port 80 is needed for the ACME challenge.</li>'
 '<li><b>.env:</b> <code>N8N_HOST=n8n.example.com</code>, <code>WEBHOOK_URL=https://n8n.example.com/</code>, <code>HTTP_PORT=80</code>, <code>HTTPS_PORT=443</code>.</li>'
 '<li><b>caddy/Caddyfile:</b> delete the <code>tls internal</code> line; optionally uncomment <code>email you@example.com</code> in the global block for expiry notices.</li>'
 '<li><b>Apply:</b> <code>docker compose up -d</code>, then watch <code>docker compose logs -f caddy</code> for "certificate obtained successfully". Test with <code>curl -I https://n8n.example.com/healthz</code> (no <code>-k</code> now).</li>'
 '<li><b>Update OAuth/webhook callbacks</b> in any external service that used the old URL.</li></ol>'
 '<h3>G. Production hardening checklist</h3><table><tbody>'
 '<tr><td>&#9744; Pin <code>n8nio/n8n</code> and <code>caddy</code> to explicit version tags</td><td>&#9744; Off-box copy of <code>./backups</code> + <code>.env</code> (encryption key) on a schedule</td></tr>'
 '<tr><td>&#9744; Quarterly restore drill with <code>restore.sh</code> on a spare host</td><td>&#9744; Host firewall (ufw/nftables): allow 22, 80, 443 only</td></tr>'
 '<tr><td>&#9744; Strong owner password + 2FA in n8n</td><td>&#9744; OS auto-updates; monthly image refresh</td></tr>'
 '<tr><td>&#9744; Monitor <code>/healthz</code> externally (e.g. free UptimeRobot)</td><td>&#9744; Rotate <code>POSTGRES_PASSWORD</code> if it is ever exposed</td></tr>'
 '</tbody></table></section>')

exec(open(ROOT+'/docs/new-sections.py').read())
doc='<!doctype html><html><head><meta charset="utf-8"><title>Self-Hosted n8n on Docker</title><style>'+css+'</style></head><body>'+''.join(body)+'</body></html>'
open(f'{ROOT}/docs/n8n-documentation.html','w').write(doc)
out=f'{ROOT}/docs/Self-Hosted-n8n-Docker-Documentation.pdf'
subprocess.run(['google-chrome','--headless=new','--no-sandbox','--disable-gpu','--no-pdf-header-footer','--print-to-pdf='+out,'file://'+ROOT+'/docs/n8n-documentation.html'],check=True,capture_output=True)
print('built',os.path.getsize(out))
