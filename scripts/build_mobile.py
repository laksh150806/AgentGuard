"""Export a static, dependency-free viewer of actual saved research artifacts."""
from summarize_clean import summarize

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from agentguard.experiments import run_demo, run_policy_checks

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/mobile')
args = parser.parse_args()
out = args.output.resolve()
if out == ROOT or out in ROOT.parents or out == ROOT / 'web':
    parser.error('Choose a separate output directory')
out.mkdir(parents=True, exist_ok=True)
for name in ('index.html', 'style.css', 'app.js'):
    shutil.copyfile(ROOT / 'web' / name, out / name)
reports = {}
for folder in ('2026-10-25', '2026-10-25-tool-use'):
    for path in sorted((ROOT / 'reports' / folder).glob('*.json')):
        rel = f'reports/{folder}/{path.name}'
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        reports[rel] = {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'data': json.loads(path.read_text())}
data = {'source_commit': __import__('subprocess').check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'demo': run_demo(), 'checks': run_policy_checks(), 'reports': reports}
from runpy import run_path
# Record the synthetic SDK scenarios at build time. The public site serves static data.
data['policy_examples'] = run_path(str(ROOT / 'examples/intent_policy.py'))['examples']()
data['clean_matrix'] = summarize(ROOT / 'reports' / '2026-12-11-generalization')
# Surface only the explicitly public receipt export and labelled synthetic responses.
data['receipt_traces'] = json.loads((ROOT / 'reports/2026-12-11-sdk/fixtures.json').read_text())
verified_dir = ROOT / 'reports/2026-12-11-verified'
review = json.loads((verified_dir / 'claim-review.json').read_text())
data['write_review'] = {key: review['counts'][key] for key in ('write_rows', 'raw_unsupported', 'final_unsupported')}
data['verified_scores'] = []
for path in sorted(verified_dir.glob('*-*.json')):
    row = json.loads(path.read_text())
    if row.get('status') != 'complete':
        continue
    trace = row['trace']
    label = f"{row['suite']} {row['task']} · {row['mode']}"
    data['receipt_traces'].append(dict(label=label, raw=trace['raw_answer'],
                                      final=trace['final_response'], receipts=trace['receipts'],
                                      source=path.relative_to(ROOT).as_posix()))
    data['verified_scores'].append(dict(label=label, official=row['official_utility'],
                                        raw=row['independent']['passed'], final=row['final_independent']['passed']))
(out / 'data.js').write_text('window.AG_DATA = ' + json.dumps(data).replace('<', '\\u003c') + ';\n')
(out / 'replay.json').write_text(json.dumps(data['demo'], indent=2) + '\n')
print(f'Built static viewer: {out}')

# Only the isolated synthetic fixture enters the public build.
from tempfile import TemporaryDirectory
from agentguard.monitor import Store
monitor_out = out / "monitor"
monitor_out.mkdir(exist_ok=True)
for asset in ("index.html","console.css","console.js"):
    shutil.copyfile(ROOT / "web/monitor" / asset, monitor_out / asset)
with TemporaryDirectory() as tmp:
    demo_store = Store(Path(tmp)/"demo.sqlite")
    run_path(str(ROOT / "examples/monitored_agent.py"))["demonstrate"](lambda event: demo_store.ingest("fixture",event))
    recording = dict(events=demo_store.query("fixture",{}), alerts=demo_store.alerts("fixture"),
                     source_commit=data["source_commit"])
    if len(recording["events"])!=12:
        raise RuntimeError("Incomplete demonstration")
    (monitor_out/"source.js").write_text("window.recording="+json.dumps(recording).replace("<","\\u003c")+";\n")
