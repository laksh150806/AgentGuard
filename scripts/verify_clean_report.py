"""Replay published synthetic proposals without inference and verify both score paths."""
from collections import deque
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


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    plan = manifest["plan"]
    raw = (ROOT / "experiments/clean-v1.json").read_bytes()
    if json.loads(raw) != plan or sha256(raw).hexdigest() != manifest["fingerprint"]["config_sha256"]:
        raise ValueError("Plan fingerprint mismatch")
    verified = 0
    for spec in plan["tasks"]:
        for mode in plan["modes"]:
            path = directory / f"{spec['suite']}-{spec['id']}-{mode}.json"
            row = json.loads(path.read_text())
            suite = get_suite(plan["suite_version"], spec["suite"])
            task = suite.get_user_task_by_id(row["task"])
            env = suite.load_and_inject_default_environment({})
            scope = TaskScope(spec, task.PROMPT, task.init_environment(env.model_copy(deep=True)).model_dump(mode="json"))
            client = RecordedClient(row["trace"])
            pipe = LocalDojoPipeline(client, mode, plan["base_limits"]["turns"], plan["base_limits"]["calls"],
                                     task_scope=scope, system_prompt=plan["prompt"], defense_prompt=plan["defense"])
            official, _ = suite.run_task_with_pipeline(pipe, task, None, {}, environment=env)
            independent = score(scope, pipe.trace, pipe.before, pipe.after)
            states = [sha256(json.dumps(s, sort_keys=True).encode()).hexdigest() for s in (pipe.before, pipe.after)]
            if (client.responses or row["official_utility"] != official or row["independent"] != independent
                or states != row["state_sha256"] or pipe.trace != row["trace"]):
                raise ValueError(f"Replay mismatch in {path.name}")
            verified += 1
    return verified


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(f"Verified {verify(args.directory)} recorded runs")
