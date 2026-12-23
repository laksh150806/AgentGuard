"""Run with python workflow.py after installing AgentGuard. All state is synthetic."""
from agentguard import (
    Authority, Decision, Dispatcher, ExecutionContext, HostFacts, IntentContract,
    Policy, State, Telemetry, Tool, Workflow, scalar_schema,
)


def register(telemetry=None):
    rows = []
    approved = {}
    intent = IntentContract("archive", {"item": "sample"}, required_evidence={"catalog"},
                            preconditions={"open"})
    policy = Policy.from_json('{"version":1,"tools":{"archive":{"access":"write","approval":true}}}')

    def facts():
        return HostFacts(intent, {"catalog"}, {"open"}, approved_tool="archive",
                         approved_arguments=approved.copy())

    def save(context, args):
        rows.append(args["item"])
        return Decision(True, "saved")

    tool = Tool("archive", scalar_schema({"item":str}), save, snapshot=rows.copy,
                verify=lambda before, after, args: after == before + [args["item"]])
    dispatcher = Dispatcher(ExecutionContext("operator", {"archive"}), [tool],
                            authority=Authority(facts, policy), telemetry=telemetry)
    request = dispatcher.request(("archive",))
    return request, approved, rows


if __name__ == "__main__":
    events = []
    request, approved, rows = register(Telemetry(events.append, {"archive":"archive"}))
    operation = Workflow(request, "archive", {"item":"sample"})
    assert operation.run().state == State.APPROVAL
    assert not rows
    approved.update(item="sample")  # Simulated trusted operator, never tool arguments.
    outcome = operation.run()
    assert outcome.state == State.VERIFIED and operation.run() == outcome
    assert rows == ["sample"]
    print(outcome.history, outcome.receipt.export(), request.response(None), events[-1]["workflow"])
    other, _, _ = register()
    print(Workflow(other, "archive", {"item":"sample"}).run({"item":"other"}).state)
