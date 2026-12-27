"""Host integration boundaries. Structural typing keeps optional backends out of core."""
from typing import Callable, Protocol, runtime_checkable
from .durable import Record
from .sdk import ExecutionRequest


@runtime_checkable
class EventExporter(Protocol):
    """Receives a validated redacted envelope. Raise on delivery failure."""
    def __call__(self, event: dict) -> None: ...


@runtime_checkable
class StoredAction(Protocol):
    def run(self, proposal: dict | None = None) -> Record: ...
    def cancel(self) -> Record: ...
    def history(self) -> tuple[Record, ...]: ...
    def recover(self, lookup: Callable[[Record], bool | None] | None = None) -> Record: ...


@runtime_checkable
class ExecutionStore(Protocol):
    """Implementations must claim before dispatch and never retry an ambiguous effect."""
    def action(self, key: str, request: ExecutionRequest, tool: str, arguments: dict,
               *, timeout: float | None = None) -> StoredAction: ...
