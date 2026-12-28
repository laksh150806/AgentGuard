"""First-party recovery drills. Execute directly to capture the elapsed times."""
from contextlib import contextmanager
import json
import multiprocessing
from pathlib import Path
import sqlite3
import sys
import tempfile
from time import perf_counter
import unittest
from urllib.error import HTTPError

from agentguard import Journal, JournalError, State
from agentguard.admin import provision, read_tokens, snapshot
from agentguard.monitor import Store
from test_durable import interrupted, operation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"examples"))
from beta_walkthrough import monitoring, exercise, audit

times = {}


@contextmanager
def timed(name):
    begin = perf_counter()
    yield
    times[name] = round(1000*(perf_counter()-begin), 3)


class Recovery(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root/"journal.db"
        Journal(self.path, "lab", initialize=True)

    def test_interrupted_snapshot(self):
        # The independent application marker survives a database restore.
        child = multiprocessing.get_context("spawn").Process(target=interrupted, args=(self.path,))
        child.start()
        child.join(15)
        self.assertEqual(child.exitcode, 31)
        marker = self.path.with_suffix(".effects")
        self.assertEqual(marker.read_text(), "1")
        copy = self.root/"backup"
        with timed("journal_backup"):
            snapshot(self.path, copy)
        self.path.rename(self.root/"quarantined")
        with timed("journal_restore_and_reconcile"):
            snapshot(copy, self.path)
            with self.assertRaises(JournalError):
                operation(self.path, principal="unrelated")
            with self.assertRaises(JournalError):
                operation(self.path, allowed=False).recover(lambda _: True)
            recovered = operation(self.path)
            self.assertEqual(recovered.recover().state, State.UNCERTAIN)
            self.assertEqual(recovered.recover(lambda _: None).state, State.UNCERTAIN)
            result = recovered.recover(lambda _: marker.read_text() == "1")
            self.assertEqual(result.state, State.VERIFIED)
            self.assertIsNone(result.receipt_id)
            self.assertEqual(operation(self.path).run(), result)
        self.assertEqual(marker.read_text(), "1")

    def test_revoked_pending_approval(self):
        self.assertEqual(operation(self.path, approval=True).run().state, State.APPROVAL)
        restored = self.root/"restored"
        snapshot(self.path, restored)
        with timed("pending_revocation"):
            self.assertEqual(operation(restored, allowed=False, approval=True, approved=True).run().state,
                             State.DENIED)
        self.assertFalse(restored.with_suffix(".effects").exists())

    def test_unavailable_journal(self):
        pending = operation(self.path)
        self.path.rename(self.root/"offline")
        with timed("storage_failure_detection"):
            with self.assertRaises(sqlite3.Error):
                pending.run()
        self.assertFalse(self.path.exists())
        self.assertFalse(self.path.with_suffix(".effects").exists())

    def test_monitor_recovery(self):
        db = self.root/"monitor.db"
        provision(self.root, "lab")
        def keys():
            return {role:k for k, (_,role) in read_tokens(self.root/"tokens.json").items()}
        old = keys()
        store = Store(db)
        source = '{"version":1,"tools":{"archive":{"access":"write","approval":true}}}'
        revision = store.change("lab", "owner", dict(action="save",source=source))["revision"]
        store.change("lab","owner",dict(action="activate", revision=revision, expected=0))
        history = store.management("lab")
        with monitoring(self.root) as port:
            receipts = exercise(port, old["ingest"])
            events = audit(port, old["read"])
        self.assertEqual(len(events),4)
        for receipt in receipts:
            event, = [e for e in events if e["call"] == receipt["call_id"]]
            self.assertEqual(event["receipt"], receipt["call_id"])
            self.assertEqual(event["request"], receipt["execution_id"])
            for field in ("authorization","execution","verification"):
                self.assertEqual(event[field], receipt[field])
        self.assertEqual(receipts[1]["execution"], "skipped")
        for data in ("sample", "different", "operator", *old.values()):
            self.assertNotIn(data, json.dumps([events,receipts]))
        with timed("monitor_backup"):
            snapshot(db,self.root/"saved")
        db.rename(self.root/"previous")
        with timed("monitor_restore"):
            snapshot(self.root/"saved",db)
        with timed("rotate_read"):
            provision(self.root,"lab","read")
        start = perf_counter()
        with monitoring(self.root) as port:
            self.assertEqual(events, audit(port, keys()["read"]))
            times["restart_through_authenticated_read"] = round((perf_counter()-start)*1000,3)
            for token,status in ((old["read"],401),(old["ingest"],403)):
                with self.assertRaises(HTTPError) as caught:
                    audit(port, token)
                caught.exception.close()
                self.assertEqual(caught.exception.code,status)
        restored = Store(db)
        self.assertEqual(restored.management("lab"),history)
        self.assertEqual(restored.query("other",{}),[])
        with self.assertRaises(ValueError):
            restored.change("other","owner",dict(action="activate",revision=revision,expected=0))


if __name__ == "__main__":
    result = unittest.main(exit=False)
    if not result.result.wasSuccessful():
        sys.exit(1)
    print(json.dumps(dict(scope="synthetic single-host first-party",milliseconds=times),indent=2))
