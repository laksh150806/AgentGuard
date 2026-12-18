import unittest
from agentguard.intent import Authority, HostFacts, IntentContract
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema


class IntentTests(unittest.TestCase):
    def setUp(self):
        self.ledger = []
        self.contract = IntentContract("pay", {"recipient":"a"}, {"minor":(10,20)}, {"tx"}, {"open"})
        self.facts = HostFacts(self.contract, {"tx"}, {"open"})
        def pay(ctx,args):
            self.ledger.append(args)
            return Decision(True, "paid")
        spec = Tool("pay", scalar_schema({"recipient":str, "minor":int}), pay, True,
                    lambda:self.ledger, lambda a,b,args:b == a+[args])
        self.dispatch = Dispatcher(ExecutionContext("owner", {"pay"}), [spec], authority=Authority(lambda:self.facts))
        self.args = {"recipient":"a","minor":15}

    def test_all_entry_points_enforce_intent(self):
        bad = dict(self.args, minor=50)
        self.assertFalse(self.dispatch.execute("pay",bad).allowed)
        self.assertEqual(self.dispatch.execute_with_receipt("pay",bad)[1].reason,"intent_range_mismatch")
        req = self.dispatch.request(("pay",))
        self.assertFalse(req.execute("pay",dict(self.args,recipient="b")).allowed)
        self.assertEqual(self.ledger,[])
        self.assertTrue(req.execute("pay",self.args).allowed)
        self.assertEqual(req.export()[-1]["verification"], "verified")
        self.assertEqual(self.dispatch.execute("pay",self.args).reason,"write_already_attempted")

    def test_host_only_requirements(self):
        for facts, reason in [(HostFacts(), "intent_required"), (HostFacts(clarification=True),"clarification_required"),
                              (HostFacts(self.contract),"evidence_required"),
                              (HostFacts(self.contract,{"tx"}),"precondition_required")]:
            self.facts = facts
            self.assertEqual(self.dispatch.execute("pay",self.args).reason,reason)
        self.assertEqual(self.ledger,[])
