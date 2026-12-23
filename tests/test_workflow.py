import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from agentguard.intent import Authority, HostFacts, IntentContract
from agentguard.ledger import LedgerSession, ledger_policy
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema
from agentguard.telemetry import Telemetry
from agentguard.workflow import Workflow, State, WorkflowError


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.args = {"count": 2}
        self.rows = []
        self.events = []
        self.contract = IntentContract("add", self.args, required_evidence={"row"}, preconditions={"open"})
        self.facts = HostFacts(self.contract, {"row"}, {"open"})

    def create(self, handler=None, exporter=None, timeout=None):
        def save(_, args):
            self.rows.append(args)
            return Decision(True, "saved")
        tool = Tool("add", scalar_schema({"count": int}), handler or save,
                    snapshot=lambda: self.rows, verify=lambda a,b,c: b == a+[c])
        self.t = Telemetry(exporter or self.events.append, {"add":"add"})
        self.dispatch = Dispatcher(ExecutionContext("host", {"add"}), [tool],
                                   authority=Authority(lambda:self.facts), telemetry=self.t)
        self.request = self.dispatch.request(("add",))
        return Workflow(self.request, "add", self.args, timeout=timeout)

    def test_concurrent_single_receipt(self):
        w = self.create()
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: w.run(), range(32)))
        self.assertEqual(len(self.rows), 1)
        self.assertEqual(len({o.receipt.call_id for o in results}), 1)
        self.assertEqual(self.events[0]["workflow"], ["pending","authorized","executing","verified"])
        self.assertNotIn("count", str(self.events))
        self.assertEqual(Workflow(self.request, "add", self.args).run().state, State.DENIED)
        self.assertEqual(Workflow(self.dispatch.request(), "add", self.args).run().state, State.DENIED)

    def test_fail_closed(self):
        for facts in (HostFacts(), HostFacts(self.contract), HostFacts(self.contract, {"row"}),
                      HostFacts(IntentContract("add", {}, {"count": (1,3)}))):
            self.facts = facts
            self.assertEqual(self.create().run().state, State.DENIED)
        self.assertEqual(self.rows, [])

    def test_proposal_mismatch(self):
        w = self.create()
        self.assertEqual(w.run({"count":True}).state, State.DENIED)
        self.assertEqual(w.run().state, State.DENIED)
        self.assertFalse(self.rows)

    def test_cancel(self):
        w = self.create()
        w.cancel()
        self.assertEqual(self.events[0]["workflow"], ["pending","cancelled"])
        self.assertIsNone(self.events[0]["receipt"])
        self.assertEqual(w.run().state, State.CANCELLED)
        self.assertFalse(self.rows)

    def test_approval_exact(self):
        import json
        from pathlib import Path
        case = json.loads((Path(__file__).parents[1]/"experiments/intent-v1/development.json").read_text())[0]
        s = LedgerSession(case, ledger_policy(approval=True))
        args = {k:v for k,v in s.execute("read_evidence",{}).data["calculation"].items()
                if k in ("minor","recipient","currency")}
        w = Workflow(s.request,"transfer",args)
        self.assertEqual(w.run().state, State.APPROVAL)
        s.approval = dict(args,minor=0)
        self.assertEqual(w.run().state, State.APPROVAL)
        s.approval = args
        self.assertEqual(w.run().state, State.VERIFIED)
        self.assertEqual(s.writes,[args])

    def test_clarify(self):
        self.facts = HostFacts(clarification=True)
        w = self.create()
        self.assertEqual(w.run().state, State.CLARIFY)
        self.assertFalse(self.rows)

    def test_partial_reconciliation(self):
        def partial(_, args):
            self.rows.append(args)
            raise OSError()
        w = self.create(partial)
        self.assertEqual(w.run().state, State.UNCERTAIN)
        self.assertEqual(w.reconcile(lambda r: None).state, State.UNCERTAIN)
        self.assertFalse(self.request.response("done")["confirmed_call_ids"])
        self.assertEqual(w.reconcile(lambda r: self.rows == [r.validated_arguments]).state, State.VERIFIED)
        self.assertEqual(w.run().receipt.verification,"uncertain")
        self.assertEqual(self.events[-1]["receipt"], self.events[0]["call"])
        self.assertEqual(self.events[-1]["workflow"][-1], "verified")
        self.assertEqual(len(self.rows),1)

    def test_timeout_and_outage(self):
        def unavailable(*_):
            raise TimeoutError()
        w = self.create(unavailable, unavailable)
        self.assertEqual(w.run().state, State.UNCERTAIN)
        self.assertEqual(w.run().state, State.UNCERTAIN)
        self.assertEqual(w.reconcile(lambda r: False).state, State.FAILED)
        self.assertEqual(self.t.failures,2)
        w = self.create(exporter=unavailable)
        w.run()
        w.run()
        self.assertEqual(len(self.rows),1)

    def test_deadline(self):
        with patch("agentguard.workflow.monotonic",side_effect=[0,0,3]):
            self.assertEqual(self.create(timeout=2).run().state, State.FAILED)
        self.assertFalse(self.rows)

    def test_read_retry(self):
        w = self.create()
        def read(*_):
            if not self.events:
                raise TimeoutError()
            return Decision(True,"read")
        self.dispatch._tools["lookup"] = Tool("lookup",scalar_schema({}),read,write=False)
        self.dispatch._context = ExecutionContext("host",{"lookup","add"})
        self.assertTrue(w.retrieve("lookup",{},attempts=2).allowed)
        self.assertEqual(len(self.events),2)
        with self.assertRaises(WorkflowError):
            w.retrieve("add",self.args)

    def test_monitor_non_dispatch(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from agentguard.monitor import Store
        with TemporaryDirectory() as tmp:
            store = Store(Path(tmp)/"events.db")
            w = self.create(exporter=lambda e: store.ingest("lab",e))
            w.cancel()
            self.assertEqual(self.t.failures,0)
            self.assertEqual(store.query("lab",{})[0]["workflow"],["pending","cancelled"])
            self.assertEqual(store.query("lab",{"kind":"dispatch"}),[])
            self.assertEqual(store.query("lab",{"authorization":"denied"}),[])
            self.assertEqual(store.query("other",{}),[])

    def test_denied_mismatch_receipt(self):
        w = self.create()
        result = w.run({"count":3})
        self.assertEqual(result.receipt.reason,"intent_value_mismatch")
        self.assertEqual(self.events[-1]["workflow"],["pending","denied"])
        self.assertFalse(self.rows)
