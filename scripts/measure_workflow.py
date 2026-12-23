"""Compare synthetic strict dispatch and workflow overhead in fresh in-memory hosts."""
from pathlib import Path
import json
import sys
import tracemalloc
from statistics import median, quantiles
from time import perf_counter_ns

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/"src"),str(root/"examples")]
from workflow import register, Workflow


def trial(assisted):
    request,approval,rows = register()
    approval.update(item="sample")
    args = {"item":"sample"}
    start = perf_counter_ns()
    if assisted:
        Workflow(request,"archive",args).run()
    else:
        request.execute("archive",args)
    elapsed = (perf_counter_ns()-start)/1000
    assert rows == ["sample"] and len(request.response(None)["confirmed_call_ids"])==1
    return elapsed


if __name__ == "__main__":
    result = {}
    for mode in (False,True):
        trial(mode)
        times = [trial(mode) for _ in range(300)]
        peaks = []
        for _ in range(100):
            tracemalloc.start()
            trial(mode)
            peaks.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
        result["workflow" if mode else "direct"] = dict(
            count=len(times),median_us=median(times),p95_us=quantiles(times,n=100,method="inclusive")[94],
            memory_samples=len(peaks),median_peak_python_bytes=median(peaks))
    print(json.dumps(result,indent=2))
