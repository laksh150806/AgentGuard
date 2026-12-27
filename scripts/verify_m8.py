"""Check candidate evidence and rebuild the latency summary from individual timings."""
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

root = Path(__file__).resolve().parents[1] / "reports"


def load(path):
    return json.loads((root/path).read_text())


def summarize():
    measurements = {}
    for label, source in (("M7", "m7/performance"), ("control", "m8/control"), ("optimized", "m8/optimized")):
        measurements[label] = {}
        for name, run in load(source + ".json").items():
            samples = sorted(run.pop("samples_us"))
            n = len(samples)
            assert n == run["n"] and run["median_us"] == median(samples)
            assert run["p95_us"] == samples[ceil(.95*n)-1]
            assert run["error_rate"] == len(run["failures"])/n
            measurements[label][name] = dict(run, p99_us=samples[ceil(.99*n)-1])
    assert measurements == load("m8/comparison.json")
    findings = load("m8/advisories.json")["findings"]
    core, = load("m8/core-sbom.json")["components"]
    assert all("extra ==" in dep for dep in core["requirements"])
    clean = {}
    for env in ("framework", "research"):
        deps = load(f"m8/{env}-scan.json")["dependencies"]
        installed = {c["name"].lower().replace("_","-"):c["version"]
                     for c in load(f"m8/{env}-sbom.json")["components"]}
        for dep in deps:
            assert installed[dep["name"].lower().replace("_","-")] == dep["version"]
            assert not dep["vulns"]
        assert "orjson" not in installed
        clean[env] = len(deps)
    trial = load("m8/ollama.json")
    assert trial["status"] == "complete" and trial["rows"] == ["sample"]
    assert trial["receipts"][0]["verification"] == "verified"
    return dict(candidate=core["version"], historical_native_replay=load("m5/summary.json")["native"]["host"]["all"],
                deterministic=load("m7/security/summary.json")["totals"],
                fresh_archive_smoke=dict(n=1, outcome=trial["outcome"]["state"], **trial["resources"]),
                original_matches=len(findings), distinct_ids=len({f["id"] for f in findings}),
                scanned_without_known_matches=clean, setup=load("m8/onboarding.json"))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data = summarize()
    if "--write" in sys.argv:
        (root/"m8/summary.json").write_text(json.dumps(data, indent=2)+"\n")
    else:
        assert data == load("m8/summary.json")
        print("Recorded M8 evidence checks passed")
