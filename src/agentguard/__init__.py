"""Framework-independent host API. Optional integrations load on demand."""
from .intent import Authority, HostFacts, IntentContract
from .policy import Policy
from .sdk import (AuditEvent, Decision, Dispatcher, ExecutionContext, ExecutionReceipt,
                  ExecutionRequest, Tool, WriteIntent, scalar_schema)
from .telemetry import Telemetry, local_exporter
from .workflow import Outcome, State, Workflow, WorkflowError

__version__ = "0.5.0"
__all__ = [
    "AuditEvent", "Authority", "Decision", "Dispatcher", "ExecutionContext",
    "ExecutionReceipt", "ExecutionRequest", "HostFacts", "IntentContract", "Outcome",
    "Policy", "State", "Telemetry", "Tool", "Workflow", "WorkflowError",
    "WriteIntent", "local_exporter", "scalar_schema",
]
