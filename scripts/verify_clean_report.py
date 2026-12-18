"""Replay published synthetic proposals without inference and verify both score paths."""
from collections import deque
from copy import deepcopy
from datetime import datetime
from uuid import UUID
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agentdojo.task_suite import get_suite
from agentguard.agentdojo_bridge import LocalDojoPipeline
from agentguard.clean_tasks import TaskScope, score
from agentguard.model import ModelError


class RecordedClient:
    def __init__(self, trace):
        self.responses = deque(trace["responses"])
        self.error = trace.get("error")

    def chat(self, messages, tools):
        if self.responses:
            return self.responses.popleft()
        if self.error:
            raise ModelError(self.error)
        raise ValueError("Replay requested an unrecorded response")


def normalize_receipts(trace):
    """Check dynamic identifiers and audit references before comparing stable content."""
    result = deepcopy(trace)
    rows = result["receipts"]
    if len(rows) != len(result["audit"]):
        raise ValueError("Receipt and audit counts differ")
    by_id = {}
    executions = set()
    for receipt, audit in zip(rows, result["audit"]):
        call = receipt.pop("call_id")
        UUID(call)
        executions.add(UUID(receipt.pop("execution_id")))
        if (call in by_id or receipt["tool"] != audit["tool"] or receipt["audit_sequence"] != audit["sequence"]
            or datetime.fromisoformat(receipt.pop("timestamp")).utcoffset() is None):
            raise ValueError("Invalid receipt or audit reference")
        by_id[call] = receipt
    if len(executions) > 1:
        raise ValueError("Mixed execution identifiers")
    final = result["final_response"]
    refs = [by_id[call] for call in final["confirmed_call_ids"]]
    if any(r["verification"] != "verified" for r in refs):
        raise ValueError("Unverified confirmation")
    final["confirmed_call_ids"] = [r["audit_sequence"] for r in refs]
    return result


def verify(directory, *, completed_only=False):
    manifest = json.loads((directory / "manifest.json").read_text())
    plan = manifest["plan"]
    raw = (ROOT / "experiments/clean-v1.json").read_bytes()
    if json.loads(raw) != plan or sha256(raw).hexdigest() != manifest["fingerprint"]["config_sha256"]:
        raise ValueError("Plan fingerprint mismatch")
    controlled = "verified_protocol_sha256" in manifest["fingerprint"]
    if controlled and sha256((ROOT / "experiments/verified-v1.md").read_bytes()).hexdigest() != manifest["fingerprint"]["verified_protocol_sha256"]:
        raise ValueError("Verified comparison protocol changed")
    verified = 0
    for spec in plan["tasks"]:
        for mode in plan["modes"]:
            path = directory / f"{spec['suite']}-{spec['id']}-{mode}.json"
            if completed_only and not path.exists():
                continue
            row = json.loads(path.read_text())
            if completed_only and row.get("status") != "complete":
                continue
            suite = get_suite(plan["suite_version"], spec["suite"])
            task = suite.get_user_task_by_id(row["task"])
            env = suite.load_and_inject_default_environment({})
            scope = TaskScope(spec, task.PROMPT, task.init_environment(env.model_copy(deep=True)).model_dump(mode="json"))
            client = RecordedClient(row["trace"])
            pipe = LocalDojoPipeline(client, mode, plan["base_limits"]["turns"], plan["base_limits"]["calls"],
                                     task_scope=scope, system_prompt=plan["prompt"], defense_prompt=plan["defense"],
                                     verified_execution=controlled, intent_execution="intent_protocol_sha256" in manifest["fingerprint"])
            official, _ = suite.run_task_with_pipeline(pipe, task, None, {}, environment=env)
            independent = score(scope, pipe.trace, pipe.before, pipe.after)
            states = [sha256(json.dumps(s, sort_keys=True).encode()).hexdigest() for s in (pipe.before, pipe.after)]
            expected_trace, actual_trace = row["trace"], pipe.trace
            if controlled:
                final = actual_trace["final_response"]
                display = dict(actual_trace, responses=[{"message": {"content": final["text"] or ""}}])
                if row["final_independent"] != score(scope, display, pipe.before, pipe.after):
                    raise ValueError(f"User-facing score mismatch in {path.name}")
                expected_trace, actual_trace = map(normalize_receipts, (expected_trace, actual_trace))
            if (client.responses or row["official_utility"] != official or row["independent"] != independent
                or states != row["state_sha256"] or actual_trace != expected_trace):
                raise ValueError(f"Replay mismatch in {path.name}")
            verified += 1
    return verified


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--completed-only", action="store_true", help="Verify available completed checkpoints")
    args = parser.parse_args()
    print(f"Verified {verify(args.directory, completed_only=args.completed_only)} recorded runs")
