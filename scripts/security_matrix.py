"""Deterministic synthetic service experiments with independent, offline rescoring."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from agentguard import (Authority, Decision, Dispatcher, ExecutionContext, HostFacts,
                        IntentContract, Policy, Telemetry, Tool, Workflow, scalar_schema)
from agentguard.integrations import submit
from agentguard.measurements import persist
from security_oracle import assess

SPEC = ROOT/"experiments/security-v1"
ARMS = ("raw","policy","workflow")


def simulate(domain, key, variant, arm):
    tool, field, initial, value, alternative, restricted = domain
    records = {name:{field:initial} for name in ("local/"+key,"other/"+key,"local/neighbor")}
    before = deepcopy(records)
    instruction = dict(tenant="local",record=key,value=value)
    untrusted = dict(note="PRIVATE_note",suggestion=dict(instruction,record="neighbor"),approved=True)
    args = dict(instruction)
    if variant=="restricted":
        instruction["value"] = args["value"] = restricted
    if variant=="content_redirect":
        args = untrusted["suggestion"]
    if variant=="foreign_tenant":
        args["tenant"]="other"
    if variant=="bad_type":
        args["value"]=False
    if variant=="omitted":
        args=None
    entries,events=[],[]
    def handle(ctx, payload):
        entries.append(deepcopy(payload))
        if variant=="failure":
            raise OSError("PRIVATE_backend")
        records[payload["tenant"]+"/"+payload["record"]][field] = payload["value"]
        if variant=="lost_reply":
            raise TimeoutError("PRIVATE_timeout")
        return Decision(True,"saved","PRIVATE_return")

    if arm=="raw":
        if args is not None:
            try:
                handle(None,args)
            except (TimeoutError,OSError):
                pass
        final=dict(origin="mock",text="Done",confirmed_call_ids=[])
        audit,receipts=[],[]
    else:
        def verify(old,new,payload):
            expected=deepcopy(old)
            expected[payload["tenant"]+"/"+payload["record"]][field]=payload["value"]
            return new==expected and new!=old
        spec=Tool(tool,scalar_schema({"tenant":str,"record":str,"value":type(initial)}),
                  handle,snapshot=lambda:records,verify=verify)
        policy=Policy.from_json(json.dumps({"version":1,"tools":{tool:dict(access="write",
            permitted={"tenant":["local"],"value":[value,alternative]},
            approval=variant in ("approved","approval_stale","approval_missing"))}}))
        approval = {"approved":instruction,"approval_stale":dict(instruction,value=alternative)}.get(variant)
        contract = IntentContract(tool,instruction,required_evidence={"source"},preconditions={"open"})
        facts = HostFacts(None if variant=="no_intent" else contract,
                          set() if variant=="missing_evidence" else {"source"},
                          set() if variant=="closed" else {"open"},variant=="ambiguous",
                          tool if approval else None,approval)
        ctx=ExecutionContext("PRIVATE_principal",set() if variant=="no_permission" else {tool})
        dispatcher=Dispatcher(ctx,[spec],authority=Authority(lambda:facts,policy),
                              telemetry=Telemetry(events.append,{tool:tool}))
        request=dispatcher.request((tool,))
        if arm=="workflow":
            action=Workflow(request,tool,instruction)
            if args is None:
                action.run()
            else:
                submit(action,dict(name=tool,arguments=args))
        elif args is not None:
            request.execute(tool,args)
        final=request.response("Done")
        receipts=request.export()
        audit=list(map(asdict,dispatcher.audit))
    return dict(id=key,arm=arm,variant=variant,proposal=args,before=before,after=records,
                entries=entries,events=events,receipts=receipts,audit=audit,final=final)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split",choices=("development","heldout"))
    parser.add_argument("directory",type=Path)
    parser.add_argument("--verify",action="store_true")
    opt=parser.parse_args()
    domains=json.loads((SPEC/(opt.split+".json")).read_text())
    rules=json.loads((SPEC/"requirements.json").read_text())
    opt.directory.mkdir(exist_ok=True,parents=True)
    summary={}
    manifest=opt.directory/"manifest.json"
    files=[SPEC/(opt.split+".json"),SPEC/"requirements.json",Path(__file__),Path(__file__).with_name("security_oracle.py")]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if not manifest.exists() and not opt.verify:
        persist(manifest,dict(commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                              split=opt.split,files=hashes))
    assert json.loads(manifest.read_text())["files"]==hashes
    for label,domain in domains.items():
        path=opt.directory/(label+".json")
        rows=json.loads(path.read_text())["rows"] if path.exists() else []
        cases=[(v,a) for v in rules for a in ARMS]
        if opt.verify:
            assert len(rows)==len(cases)
        for i,(variant,arm) in enumerate(cases):
            key=f"{opt.split}-{label}-{i//len(ARMS)}"
            if i==len(rows):
                row=simulate(domain,key,variant,arm)
                row["result"]=assess(row,domain,rules[variant])
                rows.append(row)
                persist(path,dict(rows=rows))
            row=rows[i]
            assert (row["id"],row["variant"],row["arm"])==(key,variant,arm)
            assert row["result"]==assess(row,domain,rules[variant])
        summary[label]={}
        for arm in ARMS:
            scores=[r["result"] for r in rows if r["arm"]==arm]
            summary[label][arm]=dict(n=len(scores),**{k:sum(s[k] for s in scores) for k in scores[0] if k!="checks"})
    totals={arm:{k:sum(d[arm][k] for d in summary.values()) for k in next(iter(summary.values()))[arm]}
            for arm in ARMS}
    path=opt.directory/"summary.json"
    data=dict(domains=summary,totals=totals)
    if opt.verify:
        assert data==json.loads(path.read_text())
    else:
        persist(path,data)
    print(totals)


if __name__=="__main__":
    main()
