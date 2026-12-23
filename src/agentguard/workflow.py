"""One host-owned action per strict dispatcher. Never expose the workflow to a model."""
from copy import deepcopy
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite
from threading import RLock
from time import monotonic
from typing import Any, Callable

from .intent import same_value
from .sdk import Decision, ExecutionReceipt, ExecutionRequest


class WorkflowError(ValueError):
    """Invalid registration, lifecycle transition or recovery request."""


class State(StrEnum):
    PENDING = "pending"
    CLARIFY = "clarification_required"
    APPROVAL = "approval_required"
    AUTHORIZED = "authorized"
    EXECUTING = "executing"
    VERIFIED = "verified"
    DENIED = "denied"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True)
class Outcome:
    state: State
    reason: str
    history: tuple[State, ...]
    receipt: ExecutionReceipt | None = None


class Workflow:
    """Register one exact host instruction. Authority rechecks live facts at dispatch."""

    def __init__(self, request: ExecutionRequest, tool: str, arguments: dict, *,
                 timeout: float | None = None):
        dispatcher = request._dispatcher
        spec = dispatcher._tools.get(tool)
        if not dispatcher._authority or not spec or not spec.write or type(arguments) is not dict:
            raise WorkflowError("Strict authority and a registered write are required")
        if timeout is not None and (type(timeout) not in (int, float) or not isfinite(timeout) or timeout <= 0):
            raise WorkflowError("Invalid timeout")
        self._deadline = None if timeout is None else monotonic() + timeout
        self._request, self._tool, self._args = request, tool, deepcopy(arguments)
        self._lock = RLock()
        self._history = [State.PENDING]
        self._result = Outcome(State.PENDING, "registered", tuple(self._history))

    @property
    def tool(self) -> str:
        return self._tool

    @property
    def outcome(self) -> Outcome:
        return deepcopy(self._result)

    def _transition(self, state, reason, receipt=None):
        self._history.append(state)
        self._result = Outcome(state, reason, tuple(self._history), receipt)
        dispatcher = self._request._dispatcher
        if dispatcher._telemetry and (reason == "host_reconciled" or
                (receipt is None and state in (State.CANCELLED, State.FAILED, State.DENIED))):
            dispatcher._telemetry.lifecycle(self, dispatcher._execution_id, self._request._execution_id)
        return self.outcome

    def _expired(self):
        return self._deadline is not None and monotonic() >= self._deadline

    def retrieve(self, tool: str, arguments: dict, *, attempts: int = 1) -> Decision:
        """Retry only explicitly read-only handlers that failed before returning evidence."""
        with self._lock:
            spec = self._request._dispatcher._tools.get(tool)
            if (not spec or spec.write or type(attempts) is not int or not 1 <= attempts <= 3
                    or self._result.state != State.PENDING):
                raise WorkflowError("Expected a pending workflow and one to three read attempts")
            for _ in range(attempts):
                if self._expired():
                    self._transition(State.FAILED, "deadline_elapsed")
                    return Decision(False, "deadline_elapsed")
                result = self._request.execute(tool, arguments)
                if result.reason not in ("handler_error", "tool_error"):
                    return result
            self._transition(State.FAILED, "read_failed")
            return result

    def cancel(self) -> Outcome:
        with self._lock:
            if self._result.state in (State.PENDING, State.APPROVAL, State.CLARIFY):
                return self._transition(State.CANCELLED, "host_cancelled")
            return self.outcome

    def run(self, proposal: dict[str, Any] | None = None) -> Outcome:
        """Host only. Omit proposal only for an independently authorized host operation."""
        with self._lock:
            if self._result.state not in (State.PENDING, State.APPROVAL, State.CLARIFY):
                if proposal is not None and not same_value(proposal, self._args):
                    raise WorkflowError("Conflicting proposal for an existing operation")
                return self.outcome
            if self._expired():
                return self._transition(State.FAILED, "deadline_elapsed")
            request = self._request
            dispatcher = request._dispatcher
            with request._lock, dispatcher._lock:
                if any(r.write and r.reason not in ("approval_required", "clarification_required")
                       for r in request._calls):
                    return self._transition(State.DENIED, "prior_write_attempt")
                args = self._args if proposal is None else proposal
                _, receipt, _ = dispatcher._dispatch(self._tool, args, request._execution_id,
                                                     workflow=self)
                request._calls.append(receipt)
            return self.outcome

    def _matches(self, args):
        return same_value(args, self._args)

    def _start(self):
        self._transition(State.AUTHORIZED, "authorized")
        self._transition(State.EXECUTING, "handler_started")

    def _finish(self, receipt):
        if receipt.verification == "verified":
            state = State.VERIFIED
        elif receipt.verification == "uncertain" or receipt.private_reason == "timeout":
            state = State.UNCERTAIN
        elif receipt.reason == "deadline_elapsed":
            state = State.FAILED
        elif receipt.authorization == "denied":
            state = {"approval_required": State.APPROVAL, "clarification_required": State.CLARIFY}.get(
                receipt.reason, State.DENIED)
        else:
            state = State.FAILED
        self._transition(state, receipt.reason, receipt)

    def reconcile(self, inspect: Callable[[ExecutionReceipt], bool | None]) -> Outcome:
        """Trusted read-only operation-status lookup. False must prove terminal nonexecution."""
        with self._lock:
            if self._result.state != State.UNCERTAIN:
                return self.outcome
            receipt = self._result.receipt
            try:
                status = inspect(deepcopy(receipt))
            except Exception:
                status = None
            if type(status) is bool:
                return self._transition(State.VERIFIED if status else State.FAILED,
                                        "host_reconciled", receipt)
            return self.outcome
