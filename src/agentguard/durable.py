"""Local SQLite execution journal. Host-only API, one database on one POSIX host."""
from contextlib import contextmanager, closing
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Callable

from .sdk import ExecutionRequest
from .workflow import State, Workflow, WorkflowError


class JournalError(WorkflowError):
    """Unusable journal, conflicting binding or unavailable recovery authority."""


@dataclass(frozen=True)
class Record:
    sequence: int
    state: State
    reason: str
    timestamp: str
    receipt_id: str | None


def fingerprint(*values):
    return sha256(json.dumps(values,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()


class Journal:
    """Persist only opaque bindings, state, reason codes and optional receipt references."""

    def __init__(self, path: str | Path, tenant: str, *, initialize: bool = False):
        if type(tenant) is not str or not tenant.strip() or str(path) in ("",":memory:"):
            raise JournalError("A private local file and trusted tenant are required")
        self._path = Path(path).resolve()
        self._tenant = tenant
        # Queue local writers before SQLite busy backoff. Never span a handler.
        self._writer = Lock()
        self._identity = None
        if not initialize:
            with self._transaction() as db:
                db.execute("SELECT sequence FROM transitions LIMIT 1")
            return
        os.close(os.open(self._path,os.O_CREAT | os.O_EXCL | os.O_RDWR,0o600))
        with self._transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS transitions(
                sequence INTEGER PRIMARY KEY, operation TEXT NOT NULL, binding TEXT NOT NULL,
                state TEXT NOT NULL, reason TEXT NOT NULL, receipt TEXT,
                recorded TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))""")
            db.execute("CREATE INDEX IF NOT EXISTS operation_log ON transitions(operation,sequence)")

    @contextmanager
    def _transaction(self):
        with self._writer, closing(sqlite3.connect(self._path.as_uri()+"?mode=rw",uri=True,timeout=15)) as db, db:
            # A live worker must never attach its previous operation keys to
            # a different file after an offline restore or mount replacement.
            info = self._path.stat()
            identity = (info.st_dev, info.st_ino)
            if self._identity is None:
                self._identity = identity
            elif self._identity != identity:
                raise JournalError("Journal replaced. Fence workers and reconcile before restart.")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db

    @contextmanager
    def _guard(self, exclusive=False):
        # Shared leases span the external effect and both commits. Kernel releases
        # them on process exit. Recovery needs a quiescent local journal.
        import fcntl
        fd = os.open(str(self._path)+".guard",os.O_CREAT | os.O_RDWR,0o600)
        try:
            try:
                fcntl.flock(fd,(fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise JournalError("Journal busy") from exc
            yield
        finally:
            os.close(fd)

    def action(self, key: str, request: ExecutionRequest, tool: str, arguments: dict,
               *, timeout: float | None = None) -> "DurableAction":
        if type(key) is not str or not key.strip():
            raise JournalError("A stable application operation key is required")
        return DurableAction(self, fingerprint(self._tenant,key), Workflow(request,tool,arguments,timeout=timeout))


class DurableAction:
    def __init__(self, journal, operation, workflow):
        self._journal, self._operation, self._workflow = journal, operation, workflow
        self._dispatcher = workflow._request._dispatcher
        self._binding = fingerprint(self._dispatcher._context.principal,workflow.tool,workflow._args)
        with journal._transaction() as db:
            if not self._records(db):
                self._append(db,State.PENDING,"registered")

    def _records(self, db):
        rows = db.execute("""SELECT binding,sequence,state,reason,recorded,receipt FROM transitions
                             WHERE operation=? ORDER BY sequence""",(self._operation,)).fetchall()
        if any(row[0]!=self._binding for row in rows):
            raise JournalError("Operation key is already bound to another instruction")
        return tuple(Record(seq,State(state),reason,stamp,receipt)
                     for _,seq,state,reason,stamp,receipt in rows)

    def _append(self, db, state, reason, receipt=None):
        db.execute("INSERT INTO transitions(operation,binding,state,reason,receipt) VALUES(?,?,?,?,?)",
                   (self._operation,self._binding,state.value,reason,receipt))
        return self._records(db)[-1]

    def _authorize(self):
        if not self._dispatcher._authorize_recovery(self._workflow.tool,self._workflow._args):
            raise JournalError("Current host authority required for recovery")

    def history(self) -> tuple[Record,...]:
        self._authorize()
        with self._journal._transaction() as db:
            return self._records(db)

    def cancel(self) -> Record:
        # Cancellation requires the same bound principal and tool permission,
        # even when the operation is still waiting for approval.
        if not self._dispatcher._permitted(self._workflow.tool,self._workflow._args):
            raise JournalError("Cancellation permission denied")
        with self._journal._transaction() as db:
            previous = self._records(db)[-1]
            if previous.state not in (State.PENDING,State.APPROVAL,State.CLARIFY):
                raise JournalError("Operation can no longer be cancelled")
            return self._append(db,State.CANCELLED,"host_cancelled")

    def run(self, proposal: dict | None = None) -> Record:
        """Claim once before dispatch. A lost completion commit leaves a non-retryable claim."""
        if proposal is not None and not self._workflow._matches(proposal):
            raise JournalError("Conflicting proposal")
        with self._journal._guard():
            with self._journal._transaction() as db:
                previous = self._records(db)[-1]
                claimable = previous.state in (State.PENDING,State.APPROVAL,State.CLARIFY)
                if claimable:
                    self._append(db,State.EXECUTING,"claimed")
            if not claimable:
                self._authorize()
                return previous
            # No journal transaction across host callbacks, effects or telemetry.
            outcome = self._workflow.run(proposal)
            receipt_id = outcome.receipt.call_id if outcome.receipt else None
            with self._journal._transaction() as db:
                return self._append(db,outcome.state,outcome.reason,receipt_id)

    def recover(self, lookup: Callable[[Record], bool | None] | None = None) -> Record:
        """Mark abandoned claims uncertain. Never reissue the tool, even after a negative lookup."""
        self._authorize()
        with self._journal._guard(exclusive=True):
            with self._journal._transaction() as db:
                current = self._records(db)[-1]
                if current.state==State.EXECUTING:
                    current = self._append(db,State.UNCERTAIN,"interrupted")
            if current.state!=State.UNCERTAIN or lookup is None:
                return current
            status = lookup(current)
            if type(status) is not bool:
                return current
            self._authorize()
            with self._journal._transaction() as db:
                if self._records(db)[-1] != current:
                    raise JournalError("Operation changed during reconciliation")
                return self._append(db,State.VERIFIED if status else State.FAILED,
                                    "host_reconciled",current.receipt_id)
