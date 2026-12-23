"""Synthetic tool calls. Use the local ingest token only in the application process."""
from pathlib import Path
import os
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from agentguard.workflow import Workflow
from agentguard.intent import Authority, HostFacts, IntentContract
from agentguard.policy import Policy
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema
from agentguard.telemetry import Telemetry, local_exporter


def demonstrate(exporter):
    telemetry = Telemetry(exporter, {"record":"ledger_write","list_entries":"ledger_read"})
    outcomes = []
    for scenario in ("verified","approval","outage","uncertain"):
        ledger = []
        def record(context, args):
            if scenario == "outage":
                raise OSError("Synthetic storage failure")
            ledger.append(args["count"])
            return Decision(True,"recorded")

        tools = [
            Tool("list_entries",scalar_schema({}),lambda *_: Decision(True,"read",len(ledger)),write=False),
            Tool("record",scalar_schema({"count":int}),record,True,lambda:list(ledger),
                 lambda old,new,args: scenario!="uncertain" and new==old+[args["count"]])
        ]
        import json
        config = {"version":1,"tools":{"list_entries":{"access":"read"},
                  "record":{"access":"write","ranges":{"count":[1,10]},"approval":scenario=="approval"}}}
        intent = IntentContract("record", {"count":2})
        authority = Authority(lambda:HostFacts(intent), Policy.from_json(json.dumps(config)))
        dispatcher = Dispatcher(ExecutionContext("synthetic",{"record","list_entries"}),tools,
                                authority=authority,telemetry=telemetry)
        request = dispatcher.request(("record",))
        request.execute("list_entries",{})
        if scenario=="verified":
            # Independent rejected proposals in this session precede a new host request.
            dispatcher.execute("record",{"count":11})
            dispatcher.execute("record",{"count":3})
        Workflow(request,"record",{"count":2}).run()
        if scenario=="verified":
            request.execute("record",{"count":2})
        if scenario=="outage":
            # The scripted caller asserts success despite the failed call.
            request.report_unsupported_claim(request.export()[-1]["call_id"])
        outcomes.append(request.response("Recorded"))
    if telemetry.failures:
        raise RuntimeError(f"{telemetry.failures} events could not be delivered. Inspect the ledger before retrying.")
    return outcomes


if __name__=="__main__":
    for response in demonstrate(local_exporter(os.environ["AGENTGUARD_INGEST"])):
        print(response["text"])
    print("Inspect the local feed at http://127.0.0.1:8765/")
