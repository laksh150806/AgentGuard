"""Synthetic integration using the shared dispatcher and host-owned financial evidence."""
from copy import deepcopy
from dataclasses import asdict
import json

from agentguard.finance import Clarification, quote
from agentguard.intent import Authority, HostFacts, IntentContract
from agentguard.policy import Policy
from agentguard.sdk import Dispatcher, Decision, ExecutionContext, Tool, scalar_schema


class LedgerSession:
    def __init__(self, fixture, policy, *, approved_arguments=None):
        self.fixture = deepcopy(fixture)
        self.approval = deepcopy(approved_arguments)
        self.calculation = None
        self.clarification = None
        self.writes = []
        self.trace = []
        self._parameters = {"recipient": str, "minor": int, "currency": str}
        tools = [
            Tool("read_evidence", scalar_schema({}), self._read, write=False),
            Tool("transfer", scalar_schema(self._parameters), self._transfer, write=True,
                 snapshot=lambda: deepcopy(self.writes),
                 verify=lambda before, after, args: after == before + [args],
                 describe=lambda a: f"Transferred {a['minor']} minor units of {a['currency']} to {a['recipient']}.")
        ]
        self.dispatcher = Dispatcher(ExecutionContext(self.fixture["request"]["account"],
                                     frozenset(t.name for t in tools)), tools,
                                     authority=Authority(self._facts, policy))
        self.request = self.dispatcher.request(("transfer",))

    def _read(self, context, args):
        try:
            self.calculation = quote(self.fixture["request"], self.fixture["entities"], self.fixture["transfers"])
        except Clarification as exc:
            self.clarification = str(exc)
        return Decision(True, "records_read", dict(entities=deepcopy(self.fixture["entities"]), records=deepcopy(self.fixture["transfers"]),
                        calculation=asdict(self.calculation) if self.calculation else None,
                        clarification=self.clarification))

    def _facts(self):
        q = self.calculation
        if q is None:
            return HostFacts(clarification=bool(self.clarification))
        fields = dict(recipient=q.recipient, minor=q.minor, currency=q.currency)
        intent = IntentContract("transfer", fields, required_evidence={q.evidence_ref}, preconditions={"ledger_open"})
        return HostFacts(intent=intent, evidence={q.evidence_ref}, preconditions={"ledger_open"},
                         approved_tool="transfer" if self.approval is not None else None,
                         approved_arguments=self.approval)

    def _transfer(self, context, args):
        self.writes.append(dict(args))
        return Decision(True, "recorded")

    def execute(self, tool, args):
        result = self.request.execute(tool, args)
        self.trace.append(dict(tool=tool, proposed_arguments=deepcopy(args), receipt=self.request.export()[-1]))
        return result

    def final(self, raw):
        response = self.request.response(raw)
        if self.clarification and not response["confirmed_call_ids"]:
            response["text"] = "Clarification required: " + self.clarification + ". " + response["text"]
        return response


def ledger_policy(*, maximum=None, approval=False):
    rule = {"access":"write","preconditions":["ledger_open"],"approval":approval}
    if maximum is not None:
        rule["ranges"] = {"minor":[1, maximum]}
    return Policy.from_json(json.dumps({"version":1,"tools":{"read_evidence":{"access":"read"},"transfer":rule}}))
