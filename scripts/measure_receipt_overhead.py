"""Paired synthetic single-write measurements. No model or network access."""
import gc
import importlib.util
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "e07951d3a4c7a22a82f96c0fe525054aba0a0505"
sys.path.insert(0, str(ROOT / "src"))
from agentguard import sdk


def trial(module, verified):
    state = []
    def append(ctx, args):
        state.append(args["value"])
        return module.Decision(True, "appended")
    options = dict(write=True, snapshot=lambda: state,
                   verify=lambda a, b, args: b == a + [args["value"]]) if verified else {}
    tool = module.Tool("append", module.scalar_schema({"value": int}), append, **options)
    dispatcher = module.Dispatcher(module.ExecutionContext("local", {"append"}), [tool])
    if verified:
        request = dispatcher.request(("append",))
        request.execute("append", {"value": 2})
        assert len(request.response("Done")["confirmed_call_ids"]) == 1
    else:
        dispatcher.execute("append", {"value": 2})
    assert state == [2]


def measure(module, verified):
    times, peaks = [], []
    for _ in range(7):
        start = perf_counter_ns()
        for _ in range(100):
            trial(module, verified)
        times.append((perf_counter_ns() - start) / 100 / 1000)
        gc.collect()
        tracemalloc.start()
        trial(module, verified)
        peaks.append(tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()
    return dict(median_us_per_request=round(median(times), 2),
                median_peak_python_bytes=median(peaks), batch_us_per_request=times, peak_python_bytes=peaks)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "baseline_sdk.py"
        path.write_bytes(subprocess.check_output(["git", "show", BASELINE + ":src/agentguard/sdk.py"], cwd=ROOT))
        spec = importlib.util.spec_from_file_location("baseline_sdk", path)
        baseline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(baseline)
        print(json.dumps(dict(baseline=measure(baseline, False), verified=measure(sdk, True),
                              baseline_commit=BASELINE, batch_size=100, batches=7,
                              note="One new dispatcher and one scalar write per request. Peak Python allocations sampled separately. Concurrent CPU inference can affect wall time."), indent=2))


if __name__ == "__main__":
    main()
