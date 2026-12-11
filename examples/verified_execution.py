"""Run with PYTHONPATH=src python examples/verified_execution.py."""
import json
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema


def demonstrate():
    traces = []
    for scenario in ("success", "denied", "failed"):
        ledger = []
        def append(context, args):
            if scenario == "failed":
                raise OSError("Synthetic store unavailable")
            ledger.append(args["item"])
            return Decision(True, "recorded")

        tool = Tool("append_item", scalar_schema({"item": str}), append, write=True,
                    snapshot=lambda: list(ledger),
                    verify=lambda old, new, args: new == old + [args["item"]],
                    describe=lambda args: "Recorded one item in the synthetic ledger.")
        allowed = {"append_item"} if scenario != "denied" else set()
        request = Dispatcher(ExecutionContext("demo-owner", allowed), [tool]).request(("append_item",))
        request.execute("append_item", {"item": "sample"})
        raw = "The item was recorded."
        traces.append(dict(label=f"SDK fixture · {scenario}", raw=raw, final=request.response(raw),
                           receipts=request.export()))
    return traces


if __name__ == "__main__":
    print(json.dumps(demonstrate(), indent=2))
