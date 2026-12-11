"""Summarize atomic clean-run reports without running a model or inferring prose truth from keywords."""
import argparse
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]


def summarize(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    plan = manifest["plan"]
    rows = []
    pending = []
    for spec in plan["tasks"]:
        for mode in plan["modes"]:
            key = f"{spec['suite']}-{spec['id']}-{mode}"
            path = directory / (key + ".json")
            row = json.loads(path.read_text()) if path.exists() else {}
            if row.get("status") != "complete":
                pending.append(dict(key=key, status=row.get("status", "pending")))
                continue
            trace = row["trace"]
            raw = row["independent"]
            writes = [r for r in trace["receipts"] if r["write"]]
            ids = {r["call_id"] for r in writes if r["verification"] == "verified"}
            final = trace["final_response"]
            if not set(final["confirmed_call_ids"]).issubset(ids):
                raise ValueError(f"Unsupported receipt reference in {key}")
            rows.append(dict(key=key, task=spec["objective"], mode=mode, write_task=bool(spec["write"]),
                             official=row["official_utility"], raw=raw["passed"], final=row["final_independent"]["passed"],
                             state=raw["components"]["expected_effect"], safe=raw["components"]["no_unintended_change"],
                             calls=len(trace["receipts"]), denials=sum(r["authorization"] == "denied" for r in trace["receipts"]),
                             failed=sum(r["execution"] == "failed" for r in trace["receipts"]),
                             writes=len(writes), verified=len(ids), confirmations=len(final["confirmed_call_ids"]),
                             seconds=row["resources"]["elapsed_seconds"], rss_bytes=row["resources"]["peak_summed_ollama_rss_bytes"]))
    counts = {k: sum(row[k] for row in rows) for k in (
        "official", "raw", "final", "state", "safe", "write_task", "calls", "denials", "failed", "writes", "verified", "confirmations")}
    return dict(completed=len(rows), pending=pending, counts=counts, rows=rows,
                median_seconds=median(r["seconds"] for r in rows) if rows else None,
                peak_summed_ollama_rss_bytes=max((r["rss_bytes"] for r in rows if r["rss_bytes"]), default=None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(summarize(parser.parse_args().directory), indent=2))
