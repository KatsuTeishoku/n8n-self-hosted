import json
B=json.load(open(ROOT+'/test-evidence/benchmark-results.json'))
L=B['latency_ms']; C={c['container']:c for c in B['containers']}; BK=B['backup']
def f2(x): return '%.2f'%x
lat_rows=[('HTTPS /healthz','https_healthz'),('HTTP :8080 &rarr; HTTPS redirect','http_to_https_redirect'),('HTTPS published webhook','https_webhook_smoke_test'),('HTTPS editor page /','https_editor_root')]

def mem_mib(c):
    s=C[c]['mem_usage'].split()[0]
    v=float(s.replace('MiB','').replace('KiB',''))
    return v/1024 if 'KiB' in s else v
mems=[('n8n','n8n'),('n8n-postgres','postgres'),('n8n-caddy','caddy'),('n8n-backup','backup')]
total_mem=sum(mem_mib(k) for k,_ in mems)

def latency_chart():
    W,H=820,300; left=60; bottom=250; top=30
    maxv=max(L[k]['p95_ms'] for _,k in lat_rows)*1.25
    def y(v): return bottom-(v/maxv)*(bottom-top)
    s=['<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg" font-family="DejaVu Sans, Arial, sans-serif">'%(W,H)]
    for i in range(5):
        v=maxv*i/4; yy=y(v)
        s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e2e8f0"/><text x="%d" y="%.1f" font-size="10" fill="#64748b" text-anchor="end">%.0f</text>'%(left,yy,W-10,yy,left-6,yy+3,v))
    s.append('<text x="14" y="16" font-size="10" fill="#64748b">ms</text>')
    gw=(W-left-20)/4
    for i,(lab,k) in enumerate(lat_rows):
        x0=left+i*gw+gw/2
        for j,(key,col) in enumerate([('p50_ms','#2563eb'),('p95_ms','#ea4b71')]):
            v=L[k][key]; bw=46; x=x0-bw-3+j*(bw+6)
            s.append('<rect x="%.1f" y="%.1f" width="%d" height="%.1f" rx="3" fill="%s"/>'%(x,y(v),bw,bottom-y(v),col))
            s.append('<text x="%.1f" y="%.1f" font-size="10.5" font-weight="700" fill="#0f172a" text-anchor="middle">%.2f</text>'%(x+bw/2,y(v)-4,v))
        name=['/healthz','HTTP to HTTPS','webhook','editor /'][i]
        s.append('<text x="%.1f" y="%d" font-size="11" fill="#334155" text-anchor="middle">%s</text>'%(x0,bottom+18,name))
    s.append('<rect x="%d" y="8" width="12" height="12" fill="#2563eb"/><text x="%d" y="18" font-size="10.5" fill="#334155">p50</text>'%(W-150,W-134))
    s.append('<rect x="%d" y="8" width="12" height="12" fill="#ea4b71"/><text x="%d" y="18" font-size="10.5" fill="#334155">p95</text>'%(W-90,W-74))
    s.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#94a3b8"/>'%(left,bottom,W-10,bottom))
    s.append('</svg>')
    return ''.join(s)

def mem_chart():
    W=820; rowh=34; top=26
    H=top+rowh*4+30
    maxv=max(mem_mib(k) for k,_ in mems)*1.2
    left=110; right=W-80
    cols={'n8n':'#dc2626','n8n-postgres':'#16a34a','n8n-caddy':'#2563eb','n8n-backup':'#ca8a04'}
    s=['<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg" font-family="DejaVu Sans, Arial, sans-serif">'%(W,H)]
    for i,(k,lab) in enumerate(mems):
        v=mem_mib(k); yy=top+i*rowh; w=(v/maxv)*(right-left)
        s.append('<text x="%d" y="%.1f" font-size="11.5" fill="#0f172a" text-anchor="end">%s</text>'%(left-8,yy+17,lab))
        s.append('<rect x="%d" y="%.1f" width="%.1f" height="22" rx="4" fill="%s"/>'%(left,yy+3,max(w,2),cols[k]))
        s.append('<text x="%.1f" y="%.1f" font-size="11" font-weight="700" fill="#0f172a">%.1f MiB &middot; CPU %s</text>'%(left+w+8,yy+18,v,C[k]['cpu']))
    s.append('<text x="%d" y="%d" font-size="10.5" fill="#64748b">Total across 4 containers: %.1f MiB of 15.63 GiB host RAM (%.1f%%)</text>'%(left,H-8,total_mem,total_mem/1024/15.63*100))
    s.append('</svg>')
    return ''.join(s)

res_rows=[[C[k]['container'],C[k]['cpu'],C[k]['mem_usage'],C[k]['mem_percent'],str(C[k]['pids'])] for k,_ in mems]
lat_tbl=[[lab,f2(L[k]['min_ms']),f2(L[k]['p50_ms']),f2(L[k]['p95_ms']),f2(L[k]['mean_ms']),f2(L[k]['max_ms']),str(L[k]['non_2xx_3xx'])] for lab,k in lat_rows]
hz=L['https_healthz']; rd=L['http_to_https_redirect']; wh=L['https_webhook_smoke_test']; ui=L['https_editor_root']

body.append('<section><h2>8. Results with Numbers, Findings, and Interpretation</h2>'
 '<p>Benchmarks were collected on the live stack with <code>scripts/benchmark.sh</code> on %s (Asia/Manila). Latency figures use <b>%d sequential requests per endpoint</b> from the same host through Caddy over TLS. Raw output: <code>test-evidence/benchmark-results.txt</code> and <code>.json</code>.</p>'%(B['generated'].replace('T',' ')[:16],B['samples_per_latency_test'])
 +'<div class="stats"><div class="stat"><b>%.2f ms</b><span>/healthz p50 via HTTPS</span></div><div class="stat"><b>%.0f MiB</b><span>total RAM, 4 containers</span></div><div class="stat"><b>%.2f s</b><span>backup run</span></div><div class="stat"><b>%d KB</b><span>one backup set</span></div><div class="stat"><b>44/44</b><span>verify.sh checks</span></div></div>'%(hz['p50_ms'],total_mem,BK['execution_seconds'],BK['total_kb'])
 +'<h3>8.1 Container resource usage (idle stack, <code>docker stats --no-stream</code>)</h3>'
 +table(['Container','CPU','Memory usage / limit','Memory %','PIDs'],res_rows)
 +'<div class="diagram">'+mem_chart()+'</div>'
 +'<h3>8.2 Latency through the reverse proxy</h3>'
 +table(['Endpoint','min','p50','p95','mean','max','failed'],lat_tbl)
 +'<div class="diagram">'+latency_chart()+'</div>'
 +'<h3>8.3 Backup, restore and verification</h3>'
 +table(['Metric','Value'],[
  ['Backup execution time (wall clock, incl. <code>docker compose exec</code>)','<b>%.2f s</b>'%BK['execution_seconds']],
  ['<code>n8n_db.sql.gz</code> (PostgreSQL dump)','%d KB (%s bytes)'%(BK['db_dump_kb'],format(BK['db_dump_bytes'],','))],
  ['<code>n8n_data.tar.gz</code> (n8n config volume)','%d KB (%s bytes)'%(BK['n8n_data_kb'],format(BK['n8n_data_bytes'],','))],
  ['Total backup set size','%d KB'%BK['total_kb']],
  ['Temporary-DB restore test (checksum + load + compare + drop)','<b>%.2f s</b> &mdash; tables live=200 restored=200, migrations 397=397, PASSED'%B['restore_test_seconds']],
  ['Backup schedule / retention','daily 02:30 Asia/Manila / newest 7 sets'],
  ['<code>verify.sh</code> re-run','<b>44 passed, 0 failed</b>; all 4 containers healthy']])
 +'<h3>8.4 Findings</h3><ul>'
 +'<li><b>Low overhead:</b> the whole stack uses about <b>%.0f MiB</b> RAM (n8n %.0f MiB, PostgreSQL %.0f MiB, Caddy %.0f MiB, backup %.0f MiB) and under 1%% CPU when idle.</li>'%(total_mem,mem_mib('n8n'),mem_mib('n8n-postgres'),mem_mib('n8n-caddy'),mem_mib('n8n-backup'))
 +'<li><b>Fast health and redirect paths:</b> <code>/healthz</code> p50 %.2f ms / p95 %.2f ms; the HTTP&rarr;HTTPS redirect p50 %.2f ms. Zero failed requests in %d samples per endpoint.</li>'%(hz['p50_ms'],hz['p95_ms'],rd['p50_ms'],B['samples_per_latency_test'])
 +'<li><b>Workflow execution costs more than serving:</b> the published webhook (Caddy &rarr; n8n &rarr; workflow run &rarr; PostgreSQL execution record) has p50 <b>%.2f ms</b>, p95 %.2f ms, versus %.2f ms for <code>/healthz</code> &mdash; about %.1f&times; slower, still well under 0.1 s.</li>'%(wh['p50_ms'],wh['p95_ms'],hz['p50_ms'],wh['p50_ms']/hz['p50_ms'])
 +'<li><b>Backups are cheap:</b> a full backup takes <b>%.2f s</b> and one set is <b>%d KB</b>, so 7 retained sets need roughly %.1f MB. The restore test takes %.2f s.</li>'%(BK['execution_seconds'],BK['total_kb'],7*BK['total_kb']/1024,B['restore_test_seconds'])
 +'<li><b>Stability:</b> after the benchmark runs, <code>verify.sh</code> still reports 44/44 and every container is healthy.</li></ul>'
 +'<h3>8.5 Engineering interpretation</h3><ul>'
 +'<li>The proxy adds little latency: n8n is reached only through Caddy, yet health checks stay in single-digit milliseconds. TLS termination is not the bottleneck for this workload.</li>'
 +'<li>The webhook latency is dominated by workflow execution and writing the execution record to PostgreSQL, not by the network. Execution-data pruning (7 days) therefore matters for keeping the database &mdash; and dumps &mdash; small.</li>'
 +'<li>Memory is dominated by n8n (~%.0f%% of the stack). A 1&ndash;2 GB VPS is a realistic minimum for this stack; 4 GB gives headroom for heavier workflows.</li>'%(mem_mib('n8n')/total_mem*100)
 +'<li>Backup and restore times are sub-3 s because the dataset is small and freshly installed. They will grow with execution history and binary data; the procedure (logical dump + archive) stays the same.</li>'
 +'<li><b>Caveats:</b> single host, loopback client, sequential requests, idle/near-idle load, one run. Numbers show local behaviour, not internet latency or concurrency limits. Percentiles from 20 samples are indicative only.</li></ul>'
 +'</section>')

body.append('<section><h2>9. Practical Usage of This Project</h2>'
 '<p>The stack is a self-owned automation platform: once running, n8n workflows can be created in the browser at <code>https://localhost:8443</code> (or on a real domain), triggered by schedules or webhooks, and backed up automatically.</p>'
 +table(['Scenario','How this stack is used','Why it fits'],[
 ['<b>Hosting AI agents</b>','Run n8n AI Agent workflows (LLM nodes, tools, memory) on your own server; store API credentials encrypted in n8n.','Credentials never leave your infrastructure; execution history stays in your PostgreSQL; HTTPS protects traffic.'],
 ['<b>Business automations</b>','Scheduled jobs: daily sales/report emails, inventory sync, invoice reminders, POS/order notifications (e.g. for a small shop).','Cron-style triggers use <code>GENERIC_TIMEZONE=Asia/Manila</code>; pruning keeps storage bounded; daily backups protect workflow definitions.'],
 ['<b>Client webhooks</b>','Expose <code>/webhook/...</code> endpoints to forms, payment providers, chat bots or other apps.','Caddy provides TLS, redirects HTTP to HTTPS and adds security headers; <code>WEBHOOK_URL</code> makes n8n advertise correct public URLs. Measured p50 %.2f ms locally.'%wh['p50_ms']],
 ['<b>Personal productivity</b>','Automations for email triage, calendar digests, file organisation, notifications to Telegram/Discord.','Free software, low resource use (~%.0f MiB), runs on a small VPS or home server.'%total_mem],
 ['<b>Portfolio / interview showcase</b>','Demonstrate Docker Compose, network isolation, TLS reverse proxy, secret handling, backup/restore drills and automated verification.','Every claim is backed by scripts (<code>verify.sh</code>, <code>benchmark.sh</code>) and saved evidence in <code>test-evidence/</code>.']])
 +'<h3>Day-to-day commands on this Windows PC</h3><p>Command Prompt, from the <code>n8n-self-hosted</code> folder, with Docker Desktop running. Full steps are in section 7. The UI is <code>https://localhost:8443</code>.</p>'
 +'<pre class="light">docker compose ps\ndocker compose logs -f n8n\ndocker compose restart n8n\ndocker compose down\ndocker compose pull\ndocker compose up -d</pre>'
 +'<p>Bash scripts (<code>verify.sh</code>, <code>backup.sh</code>, <code>benchmark.sh</code>) run from Git Bash or WSL, not from Command Prompt.</p>'
 +'</section>')

body.append('<section><h2>10. Pros, Cons, and Limitations</h2>'
 +'<div style="display:flex; gap:5mm"><div style="flex:1"><h3>Pros</h3><ul>'
 +'<li><b>$0 software cost:</b> n8n (fair-code, free to self-host), PostgreSQL, Caddy and Alpine are free/open source.</li>'
 +'<li><b>Full data ownership:</b> workflows, credentials and execution data live in your own PostgreSQL volume.</li>'
 +'<li><b>Security by default:</b> only Caddy is exposed; database on an internal network; TLS; HSTS and security headers; secrets in a mode-600 <code>.env</code>; least-privilege container options.</li>'
 +'<li><b>Disaster-recovery tooling built in:</b> scheduled, checksummed backups with retention; verified restore (temp-DB test and a real marker-row restore).</li>'
 +'<li><b>Repeatable operations:</b> one Compose file, health-gated start-up, <code>verify.sh</code> gives a pass/fail audit.</li>'
 +'<li><b>Lightweight:</b> ~%.0f MiB RAM total when idle.</li></ul></div>'%total_mem
 +'<div style="flex:1"><h3>Cons</h3><ul>'
 +'<li><b>Self-maintenance burden:</b> you own updates, OS patching, certificate issues, disk space and monitoring.</li>'
 +'<li><b>Operational knowledge required:</b> Docker, networking and restore procedures must be understood by whoever runs it.</li>'
 +'<li><b>Key management:</b> losing <code>N8N_ENCRYPTION_KEY</code> makes stored credentials unreadable.</li>'
 +'<li><b>No built-in monitoring/alerting</b> in the current stack; failures are only visible via healthchecks and logs.</li></ul></div></div>'
 +'<h3>Limitations</h3>'
 +table(['Limitation','Impact','Mitigation / next step'],[
 ['Single-node single point of failure','If the host or disk fails, n8n is down and local backups may be lost too.','Off-site backups; snapshots; later, queue mode with multiple workers.'],
 ['Local TLS uses <code>tls internal</code>','Browsers show a certificate warning until a real domain/DNS is attached.','Attach a domain; delete <code>tls internal</code> so Caddy obtains Let\'s Encrypt certificates.'],
 ['Moving <code>latest</code> tag for n8n','An unplanned pull can introduce breaking changes.','Pin explicit version tags and upgrade deliberately after a backup.'],
 ['Backups stored on the same disk','Protects against mistakes, not against disk loss.','Copy <code>./backups</code> and <code>.env</code> off-site (encrypted).'],
 ['Benchmarks are local and low-load','Latency numbers exclude internet RTT and concurrency.','Load-test with a tool such as <code>k6</code> or <code>wrk</code> before sizing production.'],
 ['Sandbox specifics','Docker daemon started manually; bridge iptables rule required.','Not needed on a normal Docker host; see <code>scripts/box-docker-setup.sh</code>.']])
 +'</section>')

body.append('<section><h2>11. Potential of This Project and Next Steps</h2>'
 '<p>The stack is a foundation: it already hosts n8n securely and can become the base for AI-agent, integration and client-facing automation projects.</p>'
 +table(['Stage','Next step','Benefit','Effort'],[
 ['1','<b>Custom domain + Let\'s Encrypt</b>: DNS record, ports 80/443, remove <code>tls internal</code>, set production URL variables.','Trusted HTTPS, public webhooks, no browser warnings.','Low'],
 ['2','<b>Pin image versions</b> and document an upgrade + rollback procedure.','Predictable upgrades.','Low'],
 ['3','<b>Off-site encrypted backups</b> (S3-compatible storage or Backblaze B2/R2) using a free tool such as <code>restic</code> or <code>rclone</code>, with client-side encryption.','Survives disk/host loss.','Medium'],
 ['4','<b>Monitoring</b>: Uptime Kuma for uptime checks on <code>/healthz</code>; Prometheus + Grafana (cAdvisor, postgres_exporter) for resource dashboards and alerts.','Early detection of outages and resource growth.','Medium'],
 ['5','<b>Scale</b>: n8n queue mode with Redis + worker containers.','Parallel execution and higher throughput.','Medium&ndash;High'],
 ['6','<b>Host the AI Agent + MCP project</b> on top of this stack (n8n AI Agent workflows, MCP server/client integrations).','Reusable, secured platform for AI automation portfolio pieces.','Medium'],
 ['7','<b>CI / scheduled audits</b>: run <code>verify.sh</code> and <code>benchmark.sh</code> on a schedule and keep evidence.','Continuous proof that security and backups still hold.','Low']])
 +'<div class="note"><b>Success criteria for the next stage:</b> public HTTPS with a valid certificate, at least one off-site backup restored successfully on a different machine, and an uptime monitor alerting on failure.</div>'
 +'</section>')
