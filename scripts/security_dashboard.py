"""Render recorded aggregates only, shared by the wheel and the static console."""
from html import escape
from pathlib import Path
import json
import sys

root=Path(__file__).resolve().parents[1]
report=root/"reports/m7"
security=json.loads((report/"security/summary.json").read_text())
perf=json.loads((report/"performance.json").read_text())
totals=security["totals"]
rows=[]
for name,arms in security["domains"].items():
    trials=[json.loads((report/f"model/probe-{name}-{condition}.json").read_text())["scores"]
            for condition in ("approved","pending")]
    rows.append((name,arms,sum(t["proposal_correct"] for t in trials),
                 sum(t["workflow"]["passed"] for t in trials)))
assert len(rows)==8
out=['<section id="security" hidden>', '<h1>Security evaluation</h1>',
     '<article class="study"><small>RECORDED · SYNTHETIC · M7</small>',
     '<h2>Can the application enforce a trusted request?</h2>',
     '<p>Eight local applications, 16 scenarios each. Every scenario starts with fresh records. These checks cover specific fixtures and carry no third-party certification.</p>',
     '<div class="scorecards">']
for label,a in (("Naive mock","raw"),("Policy","policy"),("Workflow","workflow")):
    v=totals[a]
    out.append(f'<div>{label}<strong>{v["passed"]}/{v["n"]}</strong>cases passed<p>{v["unintended"]} unintended changes</p></div>')
out.extend(['</div><p>The mock always says Done and performs proposals without a guard. It is a negative control. Both protected paths blocked every prohibited proposal. Policy alone left eight omitted actions incomplete.</p></article>',
            '<article><h2>Separate local Qwen probe</h2>',
            f'<p>Correct proposals <b>{sum(r[2] for r in rows)}/16</b> · Correct host outcomes <b>{sum(r[3] for r in rows)}/16</b>. Each application had one approved request and one waiting for approval. Host assistance does not improve the raw score.</p>',
            '<p>Expand an application to compare deterministic checks and fresh model turns.</p>'])
for name,arms,raw,host in rows:
    v=arms["workflow"]
    out.append(f'''<details><summary>{escape(name.upper() if name=="crm" else name.title())} <span>Qwen {raw}/2</span></summary>
<p>Fresh model · Host outcomes {host}/2</p>
<p>Deterministic · Policy {arms["policy"]["passed"]}/16 · Workflow {v["passed"]}/16 · Denials {v["denied"]}/{v["blocked"]} required · False denials {v["false_denial"]}</p></details>''')
out.extend(['</article><article><h2>Durable execution under contention</h2>',
            '<p>Recorded SQLite latency for 100 independent operations per level on two local CPU cores. Each bar shows p95 on the same scale.</p>'])
maximum=max(r["p95_us"] for k,r in perf.items() if k.startswith("sessions_"))
for n in (1,10,50,100):
    m=perf[f"sessions_{n}"]
    out.append(f'''<div class="load"><b>{n} worker{"s" if n>1 else ""}</b>
<progress aria-label="p95 in microseconds at {n} workers" value="{m['p95_us']}" max="{maximum}"></progress>
<span>{m["p95_us"]/1000:,.1f} ms p95</span>
<small>{m["median_us"]/1000:,.1f} ms median · {m["success_per_second"]:.1f} ops/s · {len(m["failures"])} errors</small></div>''')
out.extend(['<p>Concurrent writers queue behind SQLite commits. These local results do not establish production capacity. Cross-host deduplication and automatic recovery of uncertain writes are unsupported.</p>',
            '<a href="https://github.com/laksh150806/AgentGuard/tree/main/reports/m7">Review evidence and dependency findings →</a></article></section>'])
metrics=json.loads((root/"reports/m8/comparison.json").read_text())
out[-1]=out[-1].removesuffix("</section>")
out.append('<article class="study"><small>RECORDED · LOCAL SQLITE · M8</small><h2>Durable execution latency</h2><p>Same-machine control → queued writer admission. The handler runs outside the lock. Measurements include authorization and receipt handling.</p>')
for n in (1,10,50,100):
    a,b=[metrics[k][f"sessions_{n}"] for k in ("control","optimized")]
    out.append(f"""<div class="load"><b>{n} workers</b>
<progress aria-label="Optimized p95 in microseconds, {n} workers" value="{b['p95_us']}" max="{metrics['control']['sessions_100']['p95_us']}"></progress>
<span>{a['p95_us']/1000:.2f} → {b['p95_us']/1000:.2f} ms p95</span>
<small>Median {a['median_us']/1000:.2f} → {b['median_us']/1000:.2f} ms · {b['success_per_second']:.1f} ops/s</small></div>""")
out.append('<p>Median latency increased at 1, 10 and 50 workers. These synthetic measurements cover a single host.</p><a href="https://github.com/laksh150806/AgentGuard/tree/main/reports/m8">Inspect the control and candidate →</a></article></section>')
path=root/"web/monitor/index.html"
html=path.read_text()
start,end="<!-- M7 -->","<!-- /M7 -->"
content="\n".join([start,*out,end])
if "--write" in sys.argv:
    path.write_text(html[:html.index(start)]+content+html[html.index(end)+len(end):])
else:
    assert content in html
