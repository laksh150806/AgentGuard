"""Measure the incremental cost of intent and policy checking for a synthetic write."""
import gc
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from agentguard.intent import Authority,HostFacts,IntentContract
from agentguard.policy import Policy
from agentguard.sdk import Decision,Dispatcher,ExecutionContext,Tool,scalar_schema


def main():
    policy=Policy.from_json('{"version":1,"tools":{"increment":{"access":"write","ranges":{"step":[1,5]}}}}')
    facts=HostFacts(IntentContract("increment",{"step":2},required_evidence={"event"}),{"event"})
    auth=Authority(lambda:facts,policy)
    def trial(authority):
        state=[]
        def increment(context,args):
            state.append(args["step"])
            return Decision(True,"recorded")
        tool=Tool("increment",scalar_schema({"step":int}),increment,True,lambda:list(state),
                  lambda a,b,args:b==a+[args["step"]])
        d=Dispatcher(ExecutionContext("fixture",{"increment"}),[tool],authority=authority)
        req=d.request(("increment",))
        req.execute("increment",{"step":2})
        assert len(req.response("Done")["confirmed_call_ids"])==1
    samples={"receipt_only":[],"protected":[]}
    peaks={k:[] for k in samples}
    for batch in range(9):
        for name in (list(samples) if batch%2==0 else reversed(samples)):
            authority=auth if name=="protected" else None
            start=perf_counter_ns()
            for _ in range(100):
                trial(authority)
            samples[name].append((perf_counter_ns()-start)/100000)
            gc.collect()
            tracemalloc.start()
            trial(authority)
            peaks[name].append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
    print("OVERHEAD_RESULT",json.dumps({k:dict(median_us=median(samples[k]),peak_python_bytes=median(peaks[k]),
                                     batch_us=samples[k],sample_peak_bytes=peaks[k]) for k in samples}))


if __name__=="__main__":
    main()
