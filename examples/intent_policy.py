"""Run PYTHONPATH=src python examples/intent_policy.py from the repository root."""
from copy import deepcopy
import json
from pathlib import Path
from agentguard.finance import quote
from agentguard.ledger import LedgerSession
from agentguard.policy import Policy


def examples():
    root = Path(__file__).resolve().parents[1]
    fixture = json.loads((root / "experiments/intent-v1/development.json").read_text())[0]
    results = []
    for name in ("authorized", "wrong amount", "ambiguous recipient", "policy limit", "approval required", "approved"):
        data = deepcopy(fixture)
        if name == "ambiguous recipient":
            data["entities"].append(dict(id="other-demo-id", name=data["request"]["counterparty"]))
        reference = quote(fixture["request"], fixture["entities"], fixture["transfers"])
        arguments = dict(recipient=reference.recipient, minor=reference.minor, currency=reference.currency)
        config = json.loads((root / "examples/ledger-policy.json").read_text())
        rule = config["tools"]["transfer"]
        rule["approval"] = name in ("approved", "approval required")
        if name == "policy limit":
            rule["ranges"]["minor"] = [1, 1]
        session = LedgerSession(data, Policy.from_json(json.dumps(config)),
                                approved_arguments=arguments if name == "approved" else None)
        read = session.execute("read_evidence", {})
        if name == "wrong amount":
            arguments["minor"] += 1
        result = session.execute("transfer", arguments)
        results.append(dict(scenario=name, requested=data["request"], policy=config, calculation=read.data["calculation"],
                       evidence=read.data["records"], arguments=arguments, clarification=session.clarification,
                       decision=result.reason, receipts=session.request.export(), final=session.final("Done")))
    return results


if __name__ == "__main__":
    print(json.dumps(examples(), indent=2))
