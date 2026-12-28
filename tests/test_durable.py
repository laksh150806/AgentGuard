from concurrent.futures import ThreadPoolExecutor
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
from threading import Event
import unittest

from agentguard import (Authority, Decision, Dispatcher, ExecutionContext, HostFacts, IntentContract,
                        Journal, JournalError, Policy, State, Tool, scalar_schema)


def operation(path, handler=None, *, tenant="lab", key="operation", principal="operator",
              allowed=True, value=1, approval=False, approved=False, facts=None):
    marker = path.with_suffix(".effects")
    args = {"value":value}
    def save(_,payload):
        with marker.open("a") as f:
            f.write(str(payload["value"]))
        if handler:
            handler()
        return Decision(True,"saved")
    tool=Tool("save",scalar_schema({"value":int}),save,
              snapshot=lambda:marker.read_text() if marker.exists() else "",
              verify=lambda old,new,a:new==old+str(a["value"]))
    policy=Policy.from_json('{"version":1,"tools":{"save":{"access":"write","approval":true}}}') if approval else None
    provider=facts or (lambda:HostFacts(IntentContract("save",args),approved_tool="save",
                                      approved_arguments=args if approved else None))
    dispatcher=Dispatcher(ExecutionContext(principal,{"save"} if allowed else set()),[tool],
                          authority=Authority(provider,policy))
    return Journal(path,tenant).action(key,dispatcher.request(("save",)),"save",args)


def interrupted(path):
    operation(path,lambda:os._exit(31)).run()


def competing(path):
    operation(path).run()


class DurableTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"actions.db"
        self.effects=self.path.with_suffix(".effects")
        Journal(self.path,"lab",initialize=True)

    def test_restart_and_conflict(self):
        r=operation(self.path).run()
        self.assertEqual(r.state,State.VERIFIED)
        self.assertEqual(operation(self.path).run(),r)
        for args in ({"principal":"other"},{"value":2}):
            with self.assertRaises(JournalError):
                operation(self.path,**args)
        with self.assertRaises(JournalError):
            operation(self.path).run({"value":False})
        self.assertEqual(self.effects.read_text(),"1")
        self.assertNotIn(b"operator",self.path.read_bytes())

    def test_tenant(self):
        operation(self.path).run()
        operation(self.path,tenant="second").run()
        self.assertEqual(self.effects.read_text(),"11")

    def test_threads(self):
        with ThreadPoolExecutor(12) as pool:
            rows=list(pool.map(lambda i:operation(self.path).run(),range(32)))
        self.assertTrue(all(r.state in (State.EXECUTING,State.VERIFIED) for r in rows))
        self.assertEqual(self.effects.read_text(),"1")

    def test_processes(self):
        procs=[multiprocessing.get_context("spawn").Process(target=competing,args=(self.path,)) for _ in range(4)]
        for proc in procs:
            proc.start()
        for proc in procs:
            proc.join(15)
            self.assertEqual(proc.exitcode,0)
        self.assertEqual(self.effects.read_text(),"1")

    def test_process_loss(self):
        proc=multiprocessing.get_context("spawn").Process(target=interrupted,args=(self.path,))
        proc.start()
        proc.join(15)
        self.assertEqual(proc.exitcode,31)
        action=operation(self.path)
        self.assertEqual(action.run().state,State.EXECUTING)
        self.assertEqual(action.recover().state,State.UNCERTAIN)
        self.assertEqual(action.run().state,State.UNCERTAIN)
        self.assertEqual(action.recover(lambda _:self.effects.read_text()=="1").state,State.VERIFIED)
        self.assertIsNone(action.run().receipt_id)
        self.assertEqual([r.state for r in action.history()],["pending","executing","uncertain","verified"])
        self.assertEqual(self.effects.read_text(),"1")

    def test_active_claim(self):
        entered,release=Event(),Event()
        def pause():
            entered.set()
            release.wait(4)
        with ThreadPoolExecutor(1) as pool:
            task=pool.submit(operation(self.path,pause).run)
            self.assertTrue(entered.wait(3))
            action=operation(self.path)
            with self.assertRaises(JournalError):
                action.recover(lambda _:False)
            with self.assertRaises(JournalError):
                action.cancel()
            release.set()
            self.assertEqual(task.result().state,State.VERIFIED)

    def test_storage_missing(self):
        action=operation(self.path)
        self.path.unlink()
        with self.assertRaises(sqlite3.Error):
            action.run()
        with self.assertRaises(sqlite3.Error):
            operation(self.path)
        self.assertFalse(self.effects.exists())

    def test_failed_completion_commit(self):
        def reject_finish():
            with sqlite3.connect(self.path) as db:
                db.execute("""CREATE TRIGGER full BEFORE INSERT ON transitions
                           BEGIN SELECT RAISE(ABORT,'storage unavailable'); END""")
        with self.assertRaises(sqlite3.Error):
            operation(self.path,reject_finish).run()
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TRIGGER full")
        action=operation(self.path)
        self.assertEqual(action.recover().state,State.UNCERTAIN)
        self.assertEqual(action.run().state,State.UNCERTAIN)
        self.assertEqual(self.effects.read_text(),"1")

    def test_approval_restart_and_revocation(self):
        self.assertEqual(operation(self.path,approval=True).run().state,State.APPROVAL)
        self.assertFalse(self.effects.exists())
        self.assertEqual(operation(self.path,approval=True,approved=True).run().state,State.VERIFIED)
        with self.assertRaises(JournalError):
            operation(self.path,allowed=False).recover()
        with self.assertRaises(JournalError):
            operation(self.path,approval=True).run()
        self.assertEqual(self.effects.read_text(),"1")

    def test_cancellation(self):
        operation(self.path).cancel()
        a=operation(self.path)
        self.assertEqual(a.run().state,State.CANCELLED)
        self.assertEqual(a.history()[-1].reason,"host_cancelled")
        self.assertFalse(self.effects.exists())

    def test_no_automatic_retry(self):
        def lost():
            raise TimeoutError()
        self.assertEqual(operation(self.path,lost).run().state,State.UNCERTAIN)
        a=operation(self.path)
        self.assertEqual(a.recover(lambda _:None).state,State.UNCERTAIN)
        self.assertEqual(a.run().state,State.UNCERTAIN)
        self.assertEqual(self.effects.read_text(),"1")

    def test_permission_required_after_wait(self):
        operation(self.path,approval=True).run()
        self.assertEqual(operation(self.path,allowed=False).run().state,State.DENIED)
        self.assertEqual(operation(self.path).run().state,State.DENIED)
        self.assertFalse(self.effects.exists())

    def test_stale_snapshot_does_not_reopen_claim_on_live_worker(self):
        from agentguard.admin import snapshot
        action = operation(self.path)
        backup = self.path.with_suffix(".pending")
        snapshot(self.path,backup)
        self.assertEqual(action.run().state,State.VERIFIED)
        self.path.rename(self.path.with_suffix(".latest"))
        backup.rename(self.path)
        with self.assertRaises(JournalError):
            action.run()
        self.assertEqual(self.effects.read_text(),"1")

    def test_reconciliation_failure_and_inconclusive_evidence(self):
        def timeout():
            raise TimeoutError()
        def unavailable(_):
            raise OSError("Synthetic evidence outage")
        original = operation(self.path,timeout).run()
        self.assertEqual(original.state,State.UNCERTAIN)
        with self.assertRaises(OSError):
            operation(self.path).recover(unavailable)
        for value in (None,1,"yes",{"ok":True}):
            self.assertEqual(operation(self.path).recover(lambda _:value),original)
        self.assertEqual(operation(self.path).run(),original)
        self.assertEqual(self.effects.read_text(),"1")

    def test_recovery_requires_authority_after_lookup(self):
        def timeout():
            raise TimeoutError()
        current = [HostFacts(IntentContract("save",{"value":1}))]
        action = operation(self.path,timeout,facts=lambda:current[0])
        original = action.run()
        def revoked(_):
            current[0] = HostFacts()
            return True
        with self.assertRaises(JournalError):
            action.recover(revoked)
        self.assertEqual(operation(self.path).history()[-1],original)
        self.assertEqual(original.state,State.UNCERTAIN)
        self.assertEqual(self.effects.read_text(),"1")

    def test_concurrent_reconciliation_is_exclusive(self):
        entered,release = Event(),Event()
        def timeout():
            raise TimeoutError()
        def resolve(_):
            entered.set()
            return release.wait(5) and self.effects.read_text()=="1"
        action = operation(self.path,timeout)
        original = action.run()
        with ThreadPoolExecutor(1) as pool:
            task = pool.submit(action.recover,resolve)
            try:
                self.assertTrue(entered.wait(3))
                with self.assertRaises(JournalError):
                    operation(self.path).recover(lambda _:False)
            finally:
                release.set()
        resolved = task.result()
        self.assertEqual(resolved.state,State.VERIFIED)
        self.assertEqual(resolved.receipt_id,original.receipt_id)
        self.assertEqual(operation(self.path).recover(lambda _:False),resolved)
        self.assertEqual(self.effects.read_text(),"1")

    def test_negative_reconciliation_after_pre_effect_crash(self):
        import multiprocessing
        process = multiprocessing.get_context("spawn").Process(target=exit_before_effect,args=(self.path,))
        process.start()
        process.join(15)
        self.assertEqual(process.exitcode,33)
        restored = operation(self.path)
        self.assertEqual(restored.recover().state,State.UNCERTAIN)
        # Only this isolated marker can contain an effect in this fixture.
        negative = restored.recover(lambda _:self.effects.exists())
        self.assertEqual(negative.state,State.FAILED)
        self.assertIsNone(negative.receipt_id)
        self.assertEqual(operation(self.path).run(),negative)
        self.assertFalse(self.effects.exists())


def exit_before_effect(path):
    from unittest.mock import patch
    from agentguard import Workflow
    action = operation(path)
    with patch.object(Workflow,"run",side_effect=lambda *_:os._exit(33)):
        action.run()
