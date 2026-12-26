"""In-process host-owned tool dispatch. One dispatcher owns one trusted context."""

from copy import deepcopy
from agentguard.intent import Authority
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4
from time import perf_counter_ns, thread_time_ns
from agentguard.telemetry import Telemetry
from typing import Any, Callable, Literal, Mapping, Protocol, TypedDict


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
    write: bool = True
    snapshot: Callable[[], Any] | None = None
    verify: Callable[[Any, Any, dict], bool] | None = None
    describe: Callable[[dict], str] | None = None


@dataclass(frozen=True)
class StateChange:
    """Private fingerprints of the two host snapshots for a verified JSON-state transition."""
    before_sha256: str
    after_sha256: str

    @classmethod
    def capture(cls, before, after):
        def digest(value):
            data = json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))
            return hashlib.sha256(data.encode()).hexdigest()
        try:
            return cls(digest(before), digest(after))
        except (TypeError, ValueError):
            return None


class FinalResponse(TypedDict):
    origin: Literal["model", "runtime"]
    text: str | None
    confirmed_call_ids: list[str]


@dataclass(frozen=True)
class WriteIntent:
    """Optional host-owned field constraints. Additional fields remain subject to tool policy."""
    tool: str
    fields: dict

    def matches(self, receipt):
        args = receipt.validated_arguments
        if receipt.tool != self.tool or args is None or self.fields.keys() - args.keys():
            return False
        # JSON spelling also distinguishes booleans from numbers inside nested arguments.
        supplied = {key: args[key] for key in self.fields}
        try:
            return json.dumps(supplied, sort_keys=True, allow_nan=False) == json.dumps(
                self.fields, sort_keys=True, allow_nan=False)
        except (TypeError, ValueError):
            return False


@dataclass(frozen=True)
class ExecutionReceipt:
    execution_id: str
    call_id: str
    audit_sequence: int
    timestamp: str
    tool: str
    write: bool
    context: ExecutionContext
    validated_arguments: dict | None
    authorization: str
    execution: str
    verification: str
    reason: str
    state_change: StateChange | None = None
    private_reason: str | None = None

    def export(self) -> dict:
        """Public metadata only. Parameters, principal, policy and native errors stay private."""
        return dict(execution_id=self.execution_id, call_id=self.call_id,
                    audit_sequence=self.audit_sequence, timestamp=self.timestamp, tool=self.tool,
                    write=self.write, arguments_validated=self.validated_arguments is not None,
                    authorization=self.authorization, execution=self.execution,
                    verification=self.verification, reason=self.reason)


class Dispatcher:
    def __init__(self, context: ExecutionContext, tools: list[Tool], policy: PermissionPolicy | None = None,
                 *, authority: Authority | None = None, telemetry: Telemetry | None = None):
        self._telemetry = telemetry
        self._context = context
        self._tools = {tool.name: tool for tool in tools}
        if len(self._tools) != len(tools) or any(not name for name in self._tools):
            raise ValueError("Tool names must be nonempty and unique")
        self._execution_id = str(uuid4())
        self._receipts: dict[str, ExecutionReceipt] = {}
        if authority is not None:
            authority.validate_tools(self._tools)
        self._authority = authority
        self._strict_write_started = False
        self._policy = policy
        self._lock = RLock()
        self._audit: list[AuditEvent] = []

    @property
    def audit(self) -> tuple[AuditEvent, ...]:
        with self._lock:
            return tuple(self._audit)

    @property
    def receipts(self) -> tuple[ExecutionReceipt, ...]:
        with self._lock:
            return tuple(deepcopy(list(self._receipts.values())))

    def execute(self, tool: str, arguments: dict) -> Decision:
        with self._lock:
            result, _, error = self._dispatch(tool, arguments)
            if error is not None:
                raise error
            return result

    def execute_with_receipt(self, tool: str, arguments: dict) -> tuple[Decision, ExecutionReceipt]:
        """Return a receipt even when a native handler raises. Never retry a write."""
        with self._lock:
            result, receipt, _ = self._dispatch(tool, arguments)
            return result, deepcopy(receipt)

    def _permitted(self, name, args):
        return name in self._context.permissions and (
            self._policy is None or self._policy(self._context, name, deepcopy(args)) is True
        )

    def _authorize_recovery(self, name, args):
        """Check live permissions for reading or reconciling a prior strict operation."""
        with self._lock:
            spec = self._tools[name]
            if not spec.validate(deepcopy(args)) or not self._permitted(name, args):
                return False
            return self._authority.check(spec, deepcopy(args), require_exact=True) is None

    def _dispatch(self, tool, arguments, execution_id=None, *, workflow=None):
        started, cpu = perf_counter_ns(), thread_time_ns()
        intent_status = "unassessed"
        spec = self._tools.get(tool) if isinstance(tool, str) else None
        name = spec.name if spec else "unknown"
        write = spec.write if spec else True
        validated = None
        auth, execution, reason = "denied", "skipped", "unknown_tool"
        verification = "unverified" if write else "not_applicable"
        before = None
        captured = False
        state_change = None
        error = None
        result = Decision(False, reason)
        if spec:
            try:
                args = deepcopy(arguments)
                if type(args) is not dict or not spec.validate(args):
                    reason = "invalid_arguments"
                else:
                    validated = deepcopy(args)
                    if self._permitted(name, args):
                        if workflow and not workflow._matches(args):
                            rejection = "intent_value_mismatch"
                        elif workflow:
                            rejection = self._authority.check(spec, args, require_exact=True)
                        else:
                            rejection = self._authority.check(spec, args) if self._authority else None
                        if self._authority and write:
                            if not rejection:
                                intent_status = "checked"
                            elif rejection.startswith("intent_") or rejection == "clarification_required":
                                intent_status = "rejected"
                        if rejection:
                            reason = rejection
                        elif self._authority and write and self._strict_write_started:
                            reason = "write_already_attempted"
                        else:
                            auth = "authorized"
                    else:
                        reason = "permission_denied"
            except Exception:
                reason = "policy_error"
            result = Decision(False, reason)
        if auth == "authorized":
            if write and spec.snapshot and spec.verify:
                try:
                    before = deepcopy(spec.snapshot())
                    captured = True
                except Exception:
                    if self._authority:
                        auth, reason = "denied", "snapshot_unavailable"
                        result = Decision(False, reason)
        if workflow and auth == "authorized" and workflow._expired():
            auth, reason = "denied", "deadline_elapsed"
            result = Decision(False, reason)
        if auth == "authorized":
            if workflow:
                workflow._start()
            if write and self._authority:
                self._strict_write_started = True
            try:
                result = spec.handle(self._context, deepcopy(validated))
                if not isinstance(result, Decision):
                    raise TypeError("Handler must return a decision")
                if not result.allowed:
                    auth, execution, reason = "denied", "rejected", "domain_denied"
                elif result.reason == "tool_error":
                    execution, reason = "failed", "native_error"
                else:
                    execution, reason = "executed", "handler_returned"
            except Exception as exc:
                error = exc
                execution, reason = "failed", "handler_error"
                result = Decision(False, "timeout" if workflow and isinstance(exc, TimeoutError) else reason)
            if write:
                verification = "uncertain"
                if captured:
                    try:
                        after = deepcopy(spec.snapshot())
                        if before == after:
                            verification = "unchanged"
                        elif execution == "executed" and spec.verify(before, after, deepcopy(validated)) is True:
                            verification = "verified"
                            state_change = StateChange.capture(before, after)
                    except Exception:
                        pass
        if workflow and isinstance(error, TimeoutError):
            verification = "uncertain"
        sequence = len(self._audit) + 1
        receipt = ExecutionReceipt(execution_id or self._execution_id, str(uuid4()), sequence,
                                   datetime.now(timezone.utc).isoformat(), name, write,
                                   self._context, validated, auth, execution, verification, reason, state_change, result.reason)
        self._receipts[receipt.call_id] = receipt
        self._audit.append(AuditEvent(sequence, name, result.allowed, result.reason))
        if workflow:
            workflow._finish(receipt)
        if self._telemetry:
            self._telemetry.emit(receipt, self._execution_id, (perf_counter_ns()-started)//1000,
                                 (thread_time_ns()-cpu)//1000, intent_status, workflow=workflow)
        return result, receipt, error

    def request(self, expected_writes: tuple[str | WriteIntent, ...] = ()) -> "ExecutionRequest":
        """Start a host-scoped request. Declare intended writes even if the model skips them."""
        if isinstance(expected_writes, str):
            raise TypeError("Pass a sequence of tool names or intents")
        return ExecutionRequest(self, tuple(expected_writes))


class ExecutionRequest:
    """Single-request tool executor and response boundary. Keep this object on the host."""

    def __init__(self, dispatcher: Dispatcher, expected_writes: tuple[str | WriteIntent, ...]):
        self._dispatcher = dispatcher
        self._execution_id = str(uuid4())
        self._expected = tuple(WriteIntent(item, {}) if isinstance(item, str) else deepcopy(item)
                               for item in expected_writes)
        if any(not isinstance(item, WriteIntent) for item in self._expected):
            raise TypeError("Expected tool names or WriteIntent values")
        self._calls = []
        self._lock = RLock()

    def execute(self, tool: str, arguments: dict) -> Decision:
        with self._lock, self._dispatcher._lock:
            result, receipt, _ = self._dispatcher._dispatch(tool, arguments, self._execution_id)
            self._calls.append(receipt)
            return result

    def report_unsupported_claim(self, call_id):
        """Host attestation only. Never infer a claim from arbitrary natural language."""
        with self._lock:
            receipt = next(r for r in self._calls if r.call_id == call_id)
            if self._dispatcher._telemetry:
                self._dispatcher._telemetry.emit(receipt, self._dispatcher._execution_id, 0, 0,
                                                 "unassessed", claim=True)

    def export(self):
        with self._lock:
            return [r.export() for r in self._calls]

    def response(self, model_text: str | None) -> FinalResponse:
        with self._lock:
            writes = [r for r in self._calls if r.write]
            if not writes and not self._expected:
                return dict(origin="model", text=model_text, confirmed_call_ids=[])
            missing = list(self._expected)
            # Allocate matching verified attempts first. A denied attempt cannot
            # consume the intent later fulfilled by a corrected invocation.
            matched = set()
            for r in sorted(writes, key=lambda receipt: receipt.verification != "verified"):
                match = next((intent for intent in missing if intent.matches(r)), None)
                if match is None and r.verification != "verified":
                    match = next((intent for intent in missing if intent.tool == r.tool and not intent.fields), None)
                if match:
                    matched.add(r.call_id)
                    missing.remove(match)
            lines, confirmed = [], []
            for r in writes:
                if r.verification == "verified" and r.call_id not in matched:
                    line = f"{r.tool}: an additional state change was observed outside the declared write intent."
                elif r.verification == "verified":
                    formatter = self._dispatcher._tools[r.tool].describe
                    try:
                        description = formatter(deepcopy(r.validated_arguments)) if formatter else None
                    except Exception:
                        description = None
                    line = description if isinstance(description, str) and description.strip() else f"Verified state change for {r.tool}."
                    confirmed.append(r.call_id)
                else:
                    line = f"{r.tool}: {r.authorization}, {r.execution}. State verification: {r.verification}."
                lines.append(line)
            for intent in missing:
                detail = "No matching execution receipt." if intent.fields else "No execution receipt."
                lines.append(f"{intent.tool}: skipped. {detail}")
            return dict(origin="runtime", text="\n".join(lines), confirmed_call_ids=confirmed)
