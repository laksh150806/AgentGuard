"""Summarize unmodified measure_m7.py samples including nearest-rank tail latency."""
from pathlib import Path
from math import ceil
import json
root=Path(__file__).resolve().parents[1]/"reports"
result={}
for name,path in (("M7","m7/performance.json"),("control","m8/control.json"),("optimized","m8/optimized.json")):
    records=json.loads((root/path).read_text())
    result[name]={}
    for case,record in records.items():
        times=sorted(record.pop("samples_us"))
        assert len(times)==record["n"] and times[ceil(.95*len(times))-1]==record["p95_us"]
        result[name][case]=dict(record,p99_us=times[ceil(.99*len(times))-1])
print(json.dumps(result,indent=2))
