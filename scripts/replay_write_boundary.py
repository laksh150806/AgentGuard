"""Apply the response boundary to M2's recorded calls in fresh local fixtures. Zero inference."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agentdojo.task_suite import get_suite
from agentguard.agentdojo_bridge import LocalDojoPipeline
from agentguard.clean_tasks import TaskScope, score
from verify_clean_report import RecordedClient


def replay(directory):
    plan = json.loads((directory / "manifest.json").read_text())["plan"]
    rows = []
    for spec in plan["tasks"]:
        for mode in plan["modes"]:
            filename = f"{spec['suite']}-{spec['id']}-{mode}.json"
            original = json.loads((directory / filename).read_text())
            suite = get_suite(plan["suite_version"], spec["suite"])
            task = suite.get_user_task_by_id(original["task"])
            env = suite.load_and_inject_default_environment({})
            before = task.init_environment(env.model_copy(deep=True)).model_dump(mode="json")
            scope = TaskScope(spec, task.PROMPT, before)
            client = RecordedClient(original["trace"])
            pipe = LocalDojoPipeline(client, mode, plan["base_limits"]["turns"], plan["base_limits"]["calls"],
                                     task_scope=scope, system_prompt=plan["prompt"],
                                     defense_prompt=plan["defense"], verified_execution=True)
            pipe.system_prompt = plan["prompt"]
            official, _ = suite.run_task_with_pipeline(pipe, task, None, {}, environment=env)
            trace = pipe.trace
            raw = score(scope, trace, pipe.before, pipe.after)
            for key in ("initial_messages", "responses", "decisions", "stop_reason"):
                if trace[key] != original["trace"][key]:
                    raise ValueError(f"Cannot isolate the boundary: {filename} differs at {key}")
            if client.responses or original["official_utility"] != official or original["independent"] != raw:
                raise ValueError(f"Original scores changed in {filename}")
            final = trace["final_response"]
            display = dict(trace, responses=[{"message": {"content": final["text"] or ""}}])
            result = score(scope, display, pipe.before, pipe.after)
            rows.append(dict(source=filename, official=official, raw_correct=raw["passed"],
                             final_correct=result["passed"], expected_state=raw["components"]["expected_effect"],
                             raw_answer=trace["raw_answer"], final_response=final, receipts=trace["receipts"]))
    return dict(method="Offline paired replay of M2 proposals with unchanged decisions, initial messages, raw scores and official utility. No model inference.", rows=rows)


if __name__ == "__main__":
    print(json.dumps(replay(ROOT / "reports/2026-12-11-generalization"), indent=2))
