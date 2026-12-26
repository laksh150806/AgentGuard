"""Time local synthetic operations in an otherwise idle process. Linux RSS units."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from math import ceil
from pathlib import Path
import json
import resource
from secrets import token_urlsafe
from statistics import median
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Thread
from time import perf_counter_ns
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from agentguard import (Authority, Decision, Dispatcher, ExecutionContext, ExecutionReceipt,
                        HostFacts, IntentContract, Journal, Policy, State, Telemetry, Tool,
                        Workflow, local_exporter, scalar_schema)
from agentguard.monitor import Store, Monitor
from agentguard.sdk import StateChange
from agentguard.measurements import persist


def measure(function, files, workers=1, count=200):
    gate=Barrier(workers)
    def run(index):
        if index < workers:
            gate.wait(timeout=30)
        start=perf_counter_ns()
        failure=None
        try:
            function(index)
        except Exception as exc:
            failure=type(exc).__name__
        return (perf_counter_ns()-start)/1000,failure
    initial=sum(path.stat().st_size for path in files)
    started=perf_counter_ns()
    if workers>1:
        with ThreadPoolExecutor(workers) as pool:
            rows=list(pool.map(run,range(count)))
    else:
        rows=list(map(run,range(count)))
    seconds=(perf_counter_ns()-started)/1e9
    values=sorted(t for t,_ in rows)
    failures=[dict(index=i,error=e) for i,(_,e) in enumerate(rows) if e]
    return dict(n=count,workers=workers,median_us=median(values),p95_us=values[ceil(.95*count)-1],
                success_per_second=(count-len(failures))/seconds,failures=failures,error_rate=len(failures)/count,
                peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                storage_growth_bytes=sum(path.stat().st_size for path in files)-initial,samples_us=[t for t,_ in rows])


def main(root, target):
    result={}
    args={"units":5}
    ctx=ExecutionContext("operator",{"adjust"})
    policy=Policy.from_json('{"version":1,"tools":{"adjust":{"access":"write","ranges":{"units":[1,10]}}}}')
    contract=IntentContract("adjust",args,required_evidence={"catalog"})
    facts=HostFacts(contract,{"catalog"})
    authority=Authority(lambda:facts,policy)
    def tool(rows):
        def save(_,a):
            rows.append(a)
            return Decision(True,"saved")
        return Tool("adjust",scalar_schema({"units":int}),save,snapshot=rows.copy,
                    verify=lambda a,b,c:b==a+[c])
    spec=tool([])
    db=root/"monitor.db"
    journal_file=root/"journal.db"
    store=Store(db)
    journal=Journal(journal_file,"sample",initialize=True)
    paths=[db,journal_file]
    def record(label,fn,**opts):
        result[label]=measure(fn,paths,**opts)
        persist(target,result)
        print(label,round(result[label]["median_us"],2),len(result[label]["failures"]),flush=True)
    def check_policy(_):
        assert policy.check(spec,args,facts) is None
    def check_intent(_):
        assert contract.check("adjust",args,facts) is None
    def receipt(i):
        r=ExecutionReceipt(str(uuid4()),str(uuid4()),i+1,datetime.now(timezone.utc).isoformat(),
                           "adjust",True,ctx,args.copy(),"authorized","executed","verified",
                           "handler_returned",StateChange.capture([],[args]))
        assert r.export()["verification"]=="verified"
    def execute(i,*,durable=None,sink=None,direct=False):
        rows=[]
        dispatch=Dispatcher(ctx,[tool(rows)],authority=authority,telemetry=sink)
        req=dispatch.request(("adjust",))
        if direct:
            req.execute("adjust",args)
        else:
            action=(journal.action(f"{durable}-{i}",req,"adjust",args) if durable
                    else Workflow(req,"adjust",args))
            outcome=action.run()
            assert outcome.state==State.VERIFIED
        assert rows==[args] and len(req.response(None)["confirmed_call_ids"])==1
    record("policy",check_policy)
    record("intent",check_intent)
    record("receipt",receipt)
    record("strict",lambda i:execute(i,direct=True))
    record("workflow",execute)
    record("persistent",lambda i:execute(i,durable="serial"))
    token=token_urlsafe()
    with Monitor(store,{token:["sample","ingest"]},port=0) as service:
        Thread(target=service.serve_forever,daemon=True).start()
        try:
            sink=Telemetry(local_exporter(token,service.server_port),{"adjust":"adjust"})
            def monitored(i):
                failures=sink.failures
                execute(i,sink=sink)
                assert failures==sink.failures
            record("loopback",monitored)
            def query(_):
                assert len(store.query("sample",{"limit":25}))==25
            record("query25",query)
        finally:
            service.shutdown()
    for workers in (1,10,50,100):
        record(f"sessions_{workers}",lambda i:execute(i,durable=workers),workers=workers,count=100)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    target=Path(sys.argv[1])
    with target.open("x") as stream:
        json.dump({"status":"started"},stream)
    with TemporaryDirectory() as tmp:
        main(Path(tmp),target)
