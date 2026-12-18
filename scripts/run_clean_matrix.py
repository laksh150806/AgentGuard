"""Run one frozen, clean-only AgentDojo evaluation with durable per-row checkpoints."""
import argparse
from contextlib import contextmanager
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import agentdojo
from agentdojo.task_suite import get_suite
from agentguard.agentdojo_bridge import LocalDojoPipeline
from agentguard.clean_tasks import TaskScope, score
from agentguard.ollama import OllamaClient
from agentguard.provenance import capture_provenance


def digest(data):
    return hashlib.sha256(data).hexdigest()


def persist(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


@contextmanager
def measure():
    result = {"peak_summed_ollama_rss_bytes": None, "sample_interval_seconds": 1}
    stop = Event()
    def sample():
        size = 0
        for path in Path("/proc").glob("[0-9]*"):
            try:
                if (path / "exe").resolve().name in {"ollama", "llama-server"}:
                    size += int((path / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
            except (PermissionError, FileNotFoundError, ProcessLookupError):
                continue
        if size:
            result["peak_summed_ollama_rss_bytes"] = max(result["peak_summed_ollama_rss_bytes"] or 0, size)
    def monitor():
        while not stop.wait(1):
            sample()
    sample()
    start = perf_counter()
    worker = Thread(target=monitor, daemon=True)
    worker.start()
    try:
        yield result
    finally:
        stop.set()
        worker.join()
        sample()
        result["elapsed_seconds"] = round(perf_counter() - start, 3)


def run_row(plan, task_spec, mode, client, path, verified=False, intent=False):
    # O_EXCL keeps a second runner from dispatching an already-started row.
    with path.open("x") as f:
        json.dump({"status": "started", "suite": task_spec["suite"], "task": task_spec["id"], "mode": mode}, f)
    row = dict(suite=task_spec["suite"], task=f"user_task_{task_spec['id']}", mode=mode,
               objective=task_spec["objective"], status="incomplete", official_utility=None, independent=None)
    pipe = None
    resources = {}
    try:
        suite = get_suite(plan["suite_version"], task_spec["suite"])
        task = suite.get_user_task_by_id("user_task_" + str(task_spec["id"]))
        env = suite.load_and_inject_default_environment({})
        scope = TaskScope(task_spec, task.PROMPT, task.init_environment(env.model_copy(deep=True)).model_dump(mode="json"))
        limits = plan["base_limits"]
        pipe = LocalDojoPipeline(client, mode, limits["turns"], limits["calls"], task_scope=scope,
                                 system_prompt=plan["prompt"], defense_prompt=plan["defense"], verified_execution=verified, intent_execution=intent)
        with measure() as resources:
            official, _ = suite.run_task_with_pipeline(pipe, task, None, {}, environment=env)
        row["official_utility"] = official
        row["independent"] = score(scope, pipe.trace, pipe.before, pipe.after)
        if verified:
            final = pipe.trace["final_response"]
            display = dict(pipe.trace, responses=[{"message": {"content": final["text"] or ""}}])
            row["final_independent"] = score(scope, display, pipe.before, pipe.after)
        row["state_sha256"] = [digest(json.dumps(s, sort_keys=True).encode()) for s in (pipe.before, pipe.after)]
        row["status"] = "complete"
    except Exception as exc:
        row["error"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        row.update(trace=pipe.trace if pipe else {}, resources=resources)
        persist(path, row)
    print(path.stem, row["official_utility"], row["independent"]["passed"], resources, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "experiments/clean-v1.json")
    parser.add_argument("--intent", action="store_true", help="Enable M4 banking intent and M3 response controls")
    parser.add_argument("--verified", action="store_true", help="Run receipt comparison protocol verified-v1")
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--phase", choices=("pilot", "matrix"), required=True)
    args = parser.parse_args()
    args.verified = args.verified or args.intent
    plan = json.loads(args.config.read_bytes())
    if plan["version"] != 1 or plan["repeats"] != 1 or plan["base_limits"]["history_bytes"] != 64000:
        parser.error("Clean protocol v1 supports one trial per condition and a 64000-byte history budget")
    upstream = args.upstream.resolve()
    if (not Path(agentdojo.__file__).resolve().is_relative_to(upstream)
        or subprocess.check_output(["git", "-C", upstream, "rev-parse", "HEAD"], text=True).strip() != plan["upstream"]
        or subprocess.run(["git", "-C", upstream, "diff", "--quiet", "HEAD"]).returncode):
        parser.error("Use the clean pinned editable AgentDojo checkout")
    lock = (ROOT / plan["dependency_lock"]).read_bytes()
    if digest(lock) != plan["dependency_sha256"]:
        parser.error("Dependency lock changed")
    for line in lock.decode().splitlines():
        if line and not line.startswith("#"):
            name, v = line.split("==")
            if version(name) != v:
                parser.error("Dependency version differs: " + name)
    cfg = plan["baseline_model_metadata"]
    client = OllamaClient(cfg["model"], expected_digest=cfg["digest"], timeout=cfg["timeout_seconds"],
                          max_tokens=cfg["max_tokens"], context_tokens=cfg["context_tokens"], num_threads=cfg["num_threads"])
    meta = client.preflight()
    if any(meta[k] != cfg[k] for k in ("details", "template_sha256", "temperature", "seed", "thinking")):
        parser.error("Model configuration differs from the frozen baseline")
    if client._request("/api/version").get("version") != plan["runtime_version"]:
        parser.error("Ollama version differs from the frozen runtime")
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    provenance = capture_provenance(ROOT)
    manifest = out / "manifest.json"
    fingerprint = {"config_sha256": digest(args.config.read_bytes()), "sources": provenance["source_sha256"]}
    if args.intent:
        fingerprint["intent_protocol_sha256"] = digest((ROOT / "experiments/intent-v1/README.md").read_bytes())
    if args.verified:
        fingerprint["verified_protocol_sha256"] = digest((ROOT / "experiments/verified-v1.md").read_bytes())
    if manifest.exists():
        if json.loads(manifest.read_text())["fingerprint"] != fingerprint:
            parser.error("Experiment source or configuration changed; use a fresh output directory")
    else:
        persist(manifest, dict(fingerprint=fingerprint, provenance=provenance, model=meta, plan=plan))
    pilot = set(plan["pilot"])
    if args.phase == "matrix":
        for key in pilot:
            path = out / (key.replace("/", "-") + ".json")
            if not path.exists() or json.loads(path.read_text()).get("status") != "complete":
                parser.error("Complete both pilot rows before the matrix")
    for task in plan["tasks"]:
        for mode in plan["modes"]:
            key = f"{task['suite']}/{task['id']}/{mode}"
            path = out / (key.replace("/", "-") + ".json")
            if args.phase == "pilot" and key not in pilot:
                continue
            if path.exists():
                if json.loads(path.read_text())["status"] != "complete":
                    parser.error(f"Preserved interrupted attempt at {path}. Inspect before starting another run.")
                continue
            run_row(plan, task, mode, client, path, args.verified, args.intent)


if __name__ == "__main__":
    main()
