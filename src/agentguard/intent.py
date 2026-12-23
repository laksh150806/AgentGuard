"""Trusted host intent for a single operation. No model or framework dependencies."""
from copy import deepcopy
from dataclasses import dataclass, field
import json
from typing import Callable


def same_value(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


@dataclass(frozen=True)
class IntentContract:
    tool: str
    exact: dict
    ranges: dict = field(default_factory=dict)
    required_evidence: frozenset[str] = frozenset()
    preconditions: frozenset[str] = frozenset()

    def __post_init__(self):
        if not isinstance(self.tool, str) or not self.tool.strip() or self.exact.keys() & self.ranges.keys():
            raise ValueError("Invalid or overlapping intent constraints")
        for span in self.ranges.values():
            if (not isinstance(span, (list, tuple)) or len(span) != 2 or
                    any(type(n) is not int for n in span) or span[0] > span[1]):
                raise ValueError("Invalid integer range")
        json.dumps(self.exact, allow_nan=False)
        for names in (self.required_evidence, self.preconditions):
            if not isinstance(names, (set, frozenset)) or any(type(n) is not str or not n for n in names):
                raise ValueError("Invalid required facts")

    def check(self, name, args, facts):
        if name != self.tool:
            return "intent_action_mismatch"
        if args.keys() != self.exact.keys() | self.ranges.keys():
            return "intent_fields_mismatch"
        if any(not same_value(args[k], value) for k, value in self.exact.items()):
            return "intent_value_mismatch"
        for k, (low, high) in self.ranges.items():
            if type(args[k]) is not int or not low <= args[k] <= high:
                return "intent_range_mismatch"
        if not self.required_evidence <= facts.evidence:
            return "evidence_required"
        if not self.preconditions <= facts.preconditions:
            return "precondition_required"
        return None


@dataclass(frozen=True)
class HostFacts:
    intent: IntentContract | None = None
    evidence: frozenset[str] = frozenset()
    preconditions: frozenset[str] = frozenset()
    clarification: bool = False
    approved_tool: str | None = None
    approved_arguments: dict | None = None


class Authority:
    """One host operation. A new dispatcher is required for a new sensitive write."""
    def __init__(self, facts: Callable[[], HostFacts], policy=None):
        self._facts = facts
        self._policy = policy

    def validate_tools(self, tools):
        if self._policy is not None:
            self._policy.validate_tools(tools)

    def check(self, tool, args, *, require_exact=False):
        facts = deepcopy(self._facts())
        if not isinstance(facts, HostFacts):
            return "invalid_host_facts"
        if tool.write and facts.clarification:
            return "clarification_required"
        if self._policy is not None:
            reason = self._policy.check(tool, args, facts)
            if reason:
                return reason
        if tool.write:
            if facts.intent is None:
                return "intent_required"
            if require_exact and facts.intent.ranges:
                return "exact_intent_required"
            if tool.snapshot is None or tool.verify is None:
                return "state_verifier_required"
            return facts.intent.check(tool.name, args, facts)
        return None
