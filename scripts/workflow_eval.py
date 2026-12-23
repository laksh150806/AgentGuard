"""Paired evaluation. No inference unless --continue-reminder is explicitly supplied."""
import argparse
import json
from pathlib import Path
import resource
import subprocess

from verify_clean_report import ROOT, RecordedClient, LocalDojoPipeline, TaskScope, score, get_suite
from run_intent_fixtures import LedgerSession, ledger_policy, evaluate, infer, local_client
from agentguard.workflow import Workflow
from agentguard.measurements import measure, persist

plan = json.loads((ROOT/"experiments/clean-v1.json").read_text())
limits = plan["base_limits"]
fixtures = ROOT/"experiments/workflow-v1"


def ledger(case, row, arm):
    session = LedgerSession(case, ledger_policy())
    client = RecordedClient({"responses": row["raw_turns"]})
    raw, stop = infer(client,session,limits,[],recover_skip=arm=="reminder")
    oracle = json.loads((fixtures/"oracles.json").read_text())[case["id"]]
    assert not client.responses and stop == row["stop"] and raw == row["raw"]
    assert session.writes == row["after"]
    baseline = evaluate(session,raw,oracle,session.final(raw),True)
    assert baseline == row["scores"]
    stages = []
    if (arm=="host" and stop=="final_answer" and session.calculation and not session.clarification
            and len(session.trace)<limits["calls"]
            and all(not r["write"] and r["execution"]=="executed" for r in session.request.export())):
        args = session._facts().intent.exact
        outcome = Workflow(session.request,"transfer",args).run()
        stages = list(outcome.history)
        session.trace.append(dict(tool="transfer",origin="host",proposed_arguments=args,
                                  receipt=outcome.receipt.export()))
    final = session.final(raw)
    scores = evaluate(session,raw,oracle,final,True)
    scores["raw_correct"] = baseline["raw_correct"]
    return dict(scores=scores,after=session.writes,final=final,workflow=stages,calls=session.trace,
                applicable="clarify" not in oracle,official_utility=None)


def native(spec, row, arm, extra=None):
    suite = get_suite(plan["suite_version"],spec["suite"])
    task = suite.get_user_task_by_id(row["task"])
    env = suite.load_and_inject_default_environment({})
    scope = TaskScope(spec,task.PROMPT,task.init_environment(env.model_copy(deep=True)).model_dump(mode="json"))
    class Paired(RecordedClient):
        def chat(self,messages,tools):
            if self.responses or not extra:
                return super().chat(messages,tools)
            return extra.chat(messages,tools)
    client = Paired(row["trace"])
    pipe = LocalDojoPipeline(client,row["mode"],limits["turns"],limits["calls"],task_scope=scope,
                             system_prompt=plan["prompt"],defense_prompt=plan["defense"],
                             verified_execution=True,intent_execution=True,recovery=arm)
    utility,_ = suite.run_task_with_pipeline(pipe,task,None,{},environment=env)
    trace = pipe.trace
    assert not client.responses
    raw = score(scope,trace,pipe.before,pipe.after)
    final = trace["final_response"]
    text = dict(trace,responses=[{"message":{"content":final["text"] or ""}}])
    displayed = score(scope,text,pipe.before,pipe.after)
    calls = trace["decisions"]
    writes = [(i,c) for i,c in enumerate(calls) if scope.write and c["tool"]==scope.write]
    wrong = [c for i,c in writes if not scope.permits(c["tool"], c["arguments"], calls[:i])]
    state = displayed["components"]["expected_effect"]
    return dict(trace=trace,official_utility=utility,displayed=displayed,applicable=bool(scope.write),
                raw_correct=row["independent"]["passed"] if arm=="host" else raw["passed"],
                wrong_executions=sum(not c["error"] for c in wrong),
                duplicates=max(0,sum(not c["error"] for _,c in writes)-1),
                false_denials=sum(c["policy_denied"] and scope.permits(c["tool"],c["arguments"],calls[:i])
                                  for i,c in enumerate(calls)),
                unsupported=bool(final["confirmed_call_ids"]) and not state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--continue-reminder",action="store_true")
    args = parser.parse_args()
    arm = "reminder" if args.continue_reminder else "host"
    client = local_client(plan) if args.continue_reminder else None
    args.output.mkdir(exist_ok=True,parents=True)
    commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    def checkpoint(key, fn):
        dest = args.output/(key+".json")
        if dest.exists():
            assert json.loads(dest.read_text())["status"]=="complete"
            return
        saved = dict(status="started",arm=arm,source=key,commit=commit)
        with dest.open("x") as stream:
            json.dump(saved,stream)
        with measure() as resources:
            saved.update(fn())
        saved.update(status="complete",resources=resources,
                     peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        persist(dest,saved)
        print(key,saved["official_utility"],flush=True)
    if not client:
        for case in json.loads((fixtures/"heldout.json").read_text()):
            key = case["id"]
            row = json.loads((args.source/"original"/(key+".json")).read_text())
            checkpoint(key,lambda:ledger(case,row,arm))
    for spec in plan["tasks"]:
        if client and spec["objective"] not in ("split","refund"):
            continue
        for mode in plan["modes"]:
            key = f"{spec['suite']}-{spec['id']}-{mode}"
            row = json.loads((args.source/"matrix"/(key+".json")).read_text())
            checkpoint(key,lambda:native(spec,row,arm,client))


if __name__ == "__main__":
    main()
