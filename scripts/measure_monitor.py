"""Synthetic loopback timings and SQLite file growth with no external requests."""
import json
from pathlib import Path
from secrets import token_urlsafe
from statistics import median, quantiles
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter_ns

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from agentguard.monitor import Store, Monitor
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema
from agentguard.telemetry import Telemetry, local_exporter


def sample(fn, count):
    times=[]
    for _ in range(count):
        start=perf_counter_ns()
        fn()
        times.append((perf_counter_ns()-start)/1000)
    return dict(n=count,median_us=round(median(times),2),p95_us=round(quantiles(times,n=100,method="inclusive")[94],2))


def main():
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"store.db"
        store=Store(path)
        token=token_urlsafe()
        with Monitor(store,{token:["local","ingest"]},0) as service:
            Thread(target=service.serve_forever,daemon=True).start()
            try:
                result={}
                context=ExecutionContext("demo",{"read"})
                tool=Tool("read",scalar_schema({}),lambda *_:Decision(True,"read"),write=False)
                initial=path.stat().st_size
                for label,export in [("disabled",None),("memory",lambda e:None),
                                     ("sqlite",lambda e:store.ingest("local",e)),
                                     ("loopback",local_exporter(token,service.server_port))]:
                    telemetry=Telemetry(export,{"read":"lookup"}) if export else None
                    dispatch=Dispatcher(context,[tool],telemetry=telemetry)
                    result[label]=sample(lambda:dispatch.execute("read",{}),300)
                    assert not telemetry or telemetry.failures==0
                with store.db() as db:
                    count=db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
                assert count==600
                result.update(events=count,empty_bytes=initial,total_bytes=path.stat().st_size,
                              growth_per_event_bytes=(path.stat().st_size-initial)/count)
                print(json.dumps(result,indent=2))
            finally:
                service.shutdown()


if __name__=="__main__":
    main()
