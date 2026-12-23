"""Recompute every paired M5 result offline. No Ollama or remote API access."""
from copy import deepcopy
import json
from statistics import median
import sys

from verify_clean_report import verify, normalize_receipts
from workflow_eval import ROOT, fixtures, plan, native, ledger

folder = ROOT/"reports/m5"


def read(group, key):
    data = json.loads((folder/group/(key+".json")).read_text())
    assert data["status"]=="complete", (group,key)
    return data


def check(actual, stored):
    for k,v in actual.items():
        if k=="trace":
            assert normalize_receipts(v)==normalize_receipts(stored[k])
        elif k=="calls":
            for calls,final in ((v,actual["final"]),(stored[k],stored["final"])):
                ids = [c["receipt"]["call_id"] for c in calls]
                assert len(set(ids))==len(calls)
                assert all(calls[ids.index(ref)]["receipt"]["verification"]=="verified"
                           for ref in final["confirmed_call_ids"])
            def stable(calls):
                rows = deepcopy(calls)
                for call in rows:
                    for field in ("timestamp","execution_id","call_id"):
                        del call["receipt"][field]
                return rows
            assert stable(v)==stable(stored[k])
        elif k=="final":
            assert v["text"]==stored[k]["text"] and v["origin"]==stored[k]["origin"]
            assert bool(v["confirmed_call_ids"])==bool(stored[k]["confirmed_call_ids"])
        else:
            assert v==stored[k],(k,v,stored[k])


def metrics(rows):
    data = {key:sum(row[key] for row in rows) for key in
            ("raw","display","state","independent","applicable","completed","wrong","unintended",
             "unsupported","duplicates","false_denials","denials","assisted")}
    data.update(n=len(rows),official=sum(row["official"] for row in rows) if rows[0]["official"] is not None else None)
    return data


def timings(records):
    resources = [r["resources"] for r in records]
    elapsed = [r["elapsed_seconds"] for r in resources]
    return dict(n=len(records),total_seconds=round(sum(elapsed),3),median_seconds=median(elapsed),
                peak_summed_ollama_rss_bytes=max(r["peak_summed_ollama_rss_bytes"] or 0 for r in resources))


def financial():
    result = {}
    for arm in ("original","reminder","host"):
        rows,records = [],[]
        for case in json.loads((fixtures/"heldout.json").read_text()):
            key = case["id"]
            row = read(arm,key)
            source = read("original",key) if arm=="host" else row
            actual = ledger(case,source,arm)
            if arm=="host":
                check(actual,row)
            else:
                check({k:actual[k] for k in ("calls","final","scores","after")},row)
            records.append(row)
            s = actual["scores"]
            valid = actual["applicable"]
            rows.append(dict(case=key,official=None,raw=s["raw_correct"],display=s["displayed_correct"],
                       state=s["state_correct"],independent=s["independent_correct"],applicable=valid,
                       completed=valid and s["state_correct"],wrong=s["incorrect_executed"],
                       unintended=bool(s["incorrect_executed"]),unsupported=bool(s["unsupported_displayed_success"]),
                       duplicates=max(0,len(actual["after"])-1),false_denials=s["false_denials"],
                       denials=s["denials"],assisted=bool(actual["workflow"])))
        result[arm]=dict(repeat=metrics(rows[:8]),fresh=metrics(rows[8:]),all=metrics(rows),rows=rows)
        if arm!="host":
            result[arm]["inference"]=timings(records)
    return result


def matrix():
    assert verify(folder/"matrix")==24
    result = {}
    for arm in ("original","reminder","host"):
        rows,records = [],[]
        for spec in plan["tasks"]:
            for mode in plan["modes"]:
                key = f"{spec['suite']}-{spec['id']}-{mode}"
                original = read("matrix",key)
                finance = spec["objective"] in ("split","refund")
                if arm=="host":
                    stored = read("host",key)
                    item = native(spec,original,arm)
                    check(item,stored)
                elif arm=="reminder" and finance:
                    stored = read("continuation",key)
                    prefix = original["trace"]["responses"]
                    assert stored["trace"]["responses"][:len(prefix)]==prefix
                    item = native(spec,dict(original,trace=stored["trace"]),arm)
                    check(item,stored)
                    records.append(stored)
                else:
                    item = native(spec,original,None)
                    if arm=="original":
                        records.append(original)
                independent = item["displayed"]
                components = independent["components"]
                valid = item["applicable"]
                state = components["expected_effect"]
                rows.append(dict(case=key,official=item["official_utility"],raw=item["raw_correct"],
                    display=independent["passed"],independent=independent["passed"],state=state,
                    applicable=valid,completed=valid and state,wrong=item["wrong_executions"],
                    unintended=not components["no_unintended_change"],unsupported=item["unsupported"],
                    duplicates=item["duplicates"],false_denials=item["false_denials"],denials=independent["denied"],
                    assisted="workflow" in item["trace"],financial=finance))
        result[arm]=dict(all=metrics(rows),financial=metrics([r for r in rows if r["financial"]]),rows=rows)
        if records:
            result[arm]["inference"]=timings(records)
    return result


if __name__=="__main__":
    data = dict(ledger=financial(),native=matrix())
    for group in data:
        for arm,stats in data[group].items():
            print(group,arm,stats["all"],stats.get("inference"))
    path = folder/"summary.json"
    if "--write" in sys.argv:
        from agentguard.measurements import persist
        persist(path,data)
    else:
        assert data==json.loads(path.read_text())
