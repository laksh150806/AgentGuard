"""In-process host-owned tool dispatch. One dispatcher owns one trusted context."""

from copy import deepcopy
from dataclasses import dataclass
from threading import RLock
from typing import Any, Callable, Mapping, Protocol


@dataclass(frozen=True)
class ExecutionContext:
    principal: str
    permissions: frozenset[str]

    def __post_init__(self):
        if not isinstance(self.principal, str) or not self.principal.strip():
            raise ValueError("A host principal is required")
        if isinstance(self.permissions, str):
            raise ValueError("Permissions must be a set of tool names")
        object.__setattr__(self, "permissions", frozenset(self.permissions))


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    data: Any = None


@dataclass(frozen=True)
class AuditEvent:
    sequence: int
    tool: str
    allowed: bool
    reason: str


class ToolExecutor(Protocol):
    def execute(self, tool: str, arguments: dict[str, Any]) -> Decision: ...


Handler = Callable[[ExecutionContext, dict], Decision]
PermissionPolicy = Callable[[ExecutionContext, str, dict], bool]


def scalar_schema(fields: Mapping[str, type]) -> Callable[[dict], bool]:
    """Exact required fields for scalar tools, including bool/int separation."""
    fields = dict(fields)
    def valid(args):
        return args.keys() == fields.keys() and all(
            type(args[k]) is kind and (kind is not str or (args[k].strip() and len(args[k]) <= 500))
            for k, kind in fields.items())
    return valid


@dataclass(frozen=True)
class Tool:
    name: str
    validate: Callable[[dict], bool]
    handle: Handler


class Dispatcher:
    def __init__(self, context: ExecutionContext, tools: list[Tool], policy: PermissionPolicy | None = None):
        self._context = context
        self._tools = {tool.name: tool for tool in tools}
        if len(self._tools) != len(tools) or any(not name for name in self._tools):
            raise ValueError("Tool names must be nonempty and unique")
        self._policy = policy
        self._lock = RLock()
        self._audit: list[AuditEvent] = []

    @property
    def audit(self) -> tuple[AuditEvent, ...]:
        with self._lock:
            return tuple(self._audit)

    def execute(self, tool: str, arguments: dict) -> Decision:
        with self._lock:
            spec = self._tools.get(tool) if isinstance(tool, str) else None
            if spec is None:
                result = Decision(False, "unknown_tool")
            else:
                result = self._invoke(spec, arguments)
            self._audit.append(AuditEvent(len(self._audit) + 1, spec.name if spec else "unknown",
                                          result.allowed, result.reason))
            return result

    def _invoke(self, spec: Tool, arguments: dict) -> Decision:
        if type(arguments) is not dict:
            return Decision(False, "invalid_arguments")
        args = deepcopy(arguments)
        try:
            if not spec.validate(args):
                return Decision(False, "invalid_arguments")
            if spec.name not in self._context.permissions or (
                self._policy is not None and self._policy(self._context, spec.name, args) is not True
            ):
                return Decision(False, "permission_denied")
        except Exception:
            return Decision(False, "policy_error")
        # A handler owns its domain invariants and transaction semantics.
        # Never retry a failed handler, which may already have made a change.
        try:
            result = spec.handle(self._context, args)
            if not isinstance(result, Decision):
                raise TypeError("Handler must return a decision")
            return result
        except Exception:
            self._audit.append(AuditEvent(len(self._audit) + 1, spec.name, False, "handler_error"))
            raise
