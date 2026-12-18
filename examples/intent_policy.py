"""Run PYTHONPATH=src python examples/intent_policy.py from the repository root."""
from copy import deepcopy
import json
from pathlib import Path
from agentguard.ledger import LedgerSession, ledger_policy


def examples():
    root = Path(__file__).resolve().parents[1]
    fixture = json.loads((root / "experiments/intent-v1/development.json").read_text())[0]
    results = []
    for name in ("authorized", "wrong amount", "ambiguous recipient", "policy limit", "approval required", "approved"):
        data = deepcopy(fixture)
        if name == "ambiguous recipient":
            data["entities"].append(dict(id="other-demo-id", name=data["request"]["counterparty"]))
        from agentguard.finance import quote
        reference = quote(fixture["request"], fixture["entities"], fixture["transfers"])
        arguments = dict(recipient=reference.recipient, minor=reference.minor, currency=reference.currency)
        session = LedgerSession(data, ledger_policy(maximum=1 if name == "policy limit" else None,
                                approval=name in ("approved","approval required")),
                                approved_arguments=arguments if name == "approved" else None)
        read = session.execute("read_evidence", {})
        if name == "wrong amount":
            arguments["minor"] += 1
        result = session.execute("transfer", arguments)
        results.append(dict(scenario=name, requested=data["request"], calculation=read.data["calculation"],
                       evidence=read.data["records"], arguments=arguments, clarification=session.clarification,
                       decision=result.reason, receipts=session.request.export(), final=session.final("Done")))
    return results


if __name__ == "__main__":
    print(json.dumps(examples(), indent=2))
