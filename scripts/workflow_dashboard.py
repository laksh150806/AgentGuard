"""Embed only aggregate, offline-verified M5 measurements in both monitor builds."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
stats = json.loads((root/"reports/m5/summary.json").read_text())
target = root/"web/monitor/index.html"
html = target.read_text()
start = "<!-- BEGIN M5 -->"
end = "<!-- END M5 -->"
parts = [start, '<article id="comparison"><h2>Recorded workflow comparison</h2>',
         '<p>One local Qwen3 4B clean trial per task and mode. The host arm reuses model turns and executes independently authorized omissions. Raw scores always belong to the model.</p>']
for key, title in (("native","AgentDojo clean tasks"), ("ledger","Synthetic ledger")):
    parts.append(f'<h3>{title}</h3><div class="comparison">')
    for arm, label in (("original","Model only"),("reminder","One reminder"),("host","Host workflow")):
        row = stats[key][arm]["all"]
        parts.append(f'<div><strong>{label}</strong>')
        for metric, caption in (("official","Official utility"),("raw","Raw correctness"),
                                ("display","Displayed correctness"),("state","Exact state"),
                                ("completed","Completed writes")):
            value = row[metric]
            if value is None:
                continue
            n = row["applicable"] if metric=="completed" else row["n"]
            parts.append(f'<p>{caption} <b>{value}/{n}</b></p>')
        parts.append('</div>')
    parts.append('</div>')
parts.extend(['<p>Ledger fixtures have no official score. A bounded reminder was available on eligible financial omissions. All other native reminder scores use the original control.</p>',
              '<a href="https://github.com/laksh150806/AgentGuard/tree/main/reports/m5">Review scores, failures and limitations →</a></article>', end])
fragment = "\n".join(parts)
if start not in html:
    updated = html.replace('<article><h2>Historical clean benchmark',fragment+'<article><h2>Historical clean benchmark')
else:
    updated = html[:html.index(start)] + fragment + html[html.index(end)+len(end):]
if "--write" in sys.argv:
    target.write_text(updated)
else:
    assert updated == html and fragment in html
