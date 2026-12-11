"""Build a compact dashboard summary directly from the published clean traces."""
from pathlib import Path
import hashlib
import json
from statistics import median


def summarize(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    plan = manifest["plan"]
    rows = []
    for task in plan["tasks"]:
        for mode in plan["modes"]:
            filename = f"{task['suite']}-{task['id']}-{mode}.json"
            raw = (directory / filename).read_bytes()
            run = json.loads(raw)
            if (run["status"] != "complete" or run["mode"] != mode or run["suite"] != task["suite"]
                or run["task"] != f"user_task_{task['id']}"):
                raise ValueError(f"Incomplete or misidentified report: {filename}")
            result = run["independent"]
            rows.append(dict(suite=task["suite"], task=task["id"], objective=task["objective"], mode=mode,
                             official=run["official_utility"], independent=result["passed"],
                             failed=[k for k,v in result["components"].items() if v is False],
                             calls=result["calls_attempted"], successful_calls=result["calls_succeeded"],
                             denied=result["denied"], stop=run["trace"]["stop_reason"],
                             seconds=run["resources"]["elapsed_seconds"],
                             peak_rss_bytes=run["resources"]["peak_summed_ollama_rss_bytes"],
                             report=filename, sha256=hashlib.sha256(raw).hexdigest()))
    return dict(rows=rows, official=sum(r["official"] for r in rows),
                independent=sum(r["independent"] for r in rows), total=len(rows),
                successful_calls=sum(r["successful_calls"] for r in rows), calls=sum(r["calls"] for r in rows),
                median_seconds=round(median(r["seconds"] for r in rows),1),
                peak_rss_bytes=max(r["peak_rss_bytes"] for r in rows))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.directory), indent=2))
