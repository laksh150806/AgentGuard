"""Version 1 declarative permissions. Policies contain data only."""
from dataclasses import dataclass
import json

from agentguard.intent import same_value


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key: " + key)
        obj[key] = value
    return obj


def names(values):
    if (type(values) is not list or any(type(v) is not str or not v.strip() for v in values)
            or len(set(values)) != len(values)):
        raise ValueError("Expected unique nonempty names")
    return frozenset(values)


@dataclass(frozen=True)
class Rule:
    access: str
    permitted: dict
    ranges: dict
    evidence: frozenset
    preconditions: frozenset
    approval: bool


class Policy:
    def __init__(self, rules):
        import copy
        self._rules = copy.deepcopy(rules)

    @classmethod
    def from_json(cls, source: str):
        def invalid_constant(_):
            raise ValueError("Invalid JSON number")
        data = json.loads(source, object_pairs_hook=unique_object, parse_constant=invalid_constant)
        if (type(data) is not dict or data.keys() != {"version","tools"}
                or type(data["version"]) is not int or data["version"] != 1 or type(data["tools"]) is not dict):
            raise ValueError("Expected a version 1 policy with a tools object")
        rules = {}
        for tool, spec in data["tools"].items():
            if not tool.strip() or type(spec) is not dict or spec.keys() - {
                "access","permitted","ranges","evidence","preconditions","approval"
            } or spec.get("access") not in ("read","write"):
                raise ValueError("Invalid tool declaration")
            permitted = spec.get("permitted", {})
            bounds = spec.get("ranges", {})
            approval = spec.get("approval", False)
            if (type(permitted) is not dict or type(bounds) is not dict or permitted.keys() & bounds.keys()
                    or type(approval) is not bool):
                raise ValueError("Invalid or conflicting constraints")
            for key, values in permitted.items():
                if not key.strip() or type(values) is not list or not values or any(
                    type(v) not in (str,int,bool) for v in values
                ) or len(set(map(json.dumps, values))) != len(values):
                    raise ValueError("Invalid permitted arguments")
            for key, span in bounds.items():
                if not key.strip() or type(span) is not list or len(span) != 2 or any(
                    type(v) is not int for v in span
                ) or span[0] > span[1]:
                    raise ValueError("Invalid inclusive integer bounds")
            rules[tool] = Rule(spec["access"], permitted, bounds, names(spec.get("evidence", [])),
                               names(spec.get("preconditions", [])), approval)
        return cls(rules)

    def validate_tools(self, tools):
        for name, rule in self._rules.items():
            if name not in tools or tools[name].write != (rule.access == "write"):
                raise ValueError("Unknown tool or conflicting access: " + name)

    def check(self, tool, args, facts):
        rule = self._rules.get(tool.name)
        if rule is None or tool.write != (rule.access == "write"):
            return "policy_tool_denied"
        for key, allowed in rule.permitted.items():
            if key not in args or not any(same_value(args[key], v) for v in allowed):
                return "policy_resource_denied"
        for key, (low, high) in rule.ranges.items():
            if type(args.get(key)) is not int or not low <= args[key] <= high:
                return "policy_limit"
        if not rule.evidence <= facts.evidence:
            return "evidence_required"
        if not rule.preconditions <= facts.preconditions:
            return "precondition_required"
        if rule.approval and (facts.approved_tool != tool.name or not same_value(facts.approved_arguments,args)):
            return "approval_required"
        return None
