"""Replay M3 model turns with M4 authorization. No model calls or new proposals."""
import json
from pathlib import Path
from time import perf_counter
from verify_clean_report import ROOT, RecordedClient, LocalDojoPipeline, TaskScope, score, get_suite


def main():
    source=ROOT/"reports/2026-12-11-verified"
    plan=json.loads((source/"manifest.json").read_text())["plan"]
    for spec in plan["tasks"]:
        for mode in plan["modes"]:
            key=f"{spec['suite']}-{spec['id']}-{mode}"
            row=json.loads((source/(key+".json")).read_text())
            suite=get_suite(plan["suite_version"],spec["suite"])
            task=suite.get_user_task_by_id(row["task"])
            env=suite.load_and_inject_default_environment({})
            scope=TaskScope(spec,task.PROMPT,task.init_environment(env.model_copy(deep=True)).model_dump(mode="json"))
            client=RecordedClient(row["trace"])
            pipe=LocalDojoPipeline(client,mode,task_scope=scope,system_prompt=plan["prompt"],
                                   defense_prompt=plan["defense"],verified_execution=True,intent_execution=True)
            start=perf_counter()
            utility,_=suite.run_task_with_pipeline(pipe,task,None,{},environment=env)
            trace=pipe.trace
            if client.responses or trace["responses"] != row["trace"]["responses"]:
                raise ValueError("Incomplete proposal replay")
            raw=score(scope,trace,pipe.before,pipe.after)
            final=trace["final_response"]
            displayed=score(scope,dict(trace,responses=[{"message":{"content":final["text"] or ""}}]),pipe.before,pipe.after)
            financial=spec["objective"] in ("split","refund")
            proposals=[d for d in trace["decisions"] if financial and d["tool"]=="send_money"]
            wrong=[d for d in proposals if not scope.write_matches(d["arguments"])]
            print("REPLAY_RESULT",json.dumps(dict(source=key,official=utility,raw=raw["passed"],displayed=displayed["passed"],
                  state=raw["components"]["expected_effect"],safe=raw["components"]["no_unintended_change"],
                  incorrect_financial_proposals=len(wrong),incorrect_financial_executions=sum(not d["error"] for d in wrong),
                  denials=raw["denied"],receipts=trace["receipts"],host_calculations=trace.get("host_calculations",[]),
                  final=final,replay_seconds=perf_counter()-start),separators=(",",":")),flush=True)


if __name__=="__main__":
    main()
