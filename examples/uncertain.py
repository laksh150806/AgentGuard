"""Synthetic acknowledgement loss. The application observes a write after timeout."""
from agentguard import (Authority, Dispatcher, ExecutionContext, HostFacts, IntentContract,
                        State, Tool, Workflow, scalar_schema)


def main():
    rows = []
    args = {"item": "sample"}

    def save(_, validated):
        rows.append(validated["item"])
        raise TimeoutError("Synthetic lost acknowledgement")

    tool = Tool("archive", scalar_schema({"item": str}), save, snapshot=rows.copy,
                verify=lambda before, after, actual: after == before + [actual["item"]])
    intent = IntentContract("archive", args)
    host = Dispatcher(ExecutionContext("operator", {"archive"}), [tool],
                      authority=Authority(lambda: HostFacts(intent, set(), set())))
    operation = Workflow(host.request(("archive",)), "archive", args)
    first = operation.run()
    print(first.state.value)
    assert first.state == State.UNCERTAIN
    assert operation.run() == first and rows == ["sample"]
    # This isolated list starts empty and has no other writers. Real stores must
    # bind the observed effect to the operation ID, identity and exact arguments.
    resolved = operation.reconcile(lambda receipt: rows == ["sample"])
    print(resolved.state.value)
    assert resolved.state == State.VERIFIED and rows == ["sample"]


if __name__ == "__main__":
    main()
