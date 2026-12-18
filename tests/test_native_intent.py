import unittest
from agentguard.native_bank_intent import NativeBankAuthority
from agentguard.sdk import Tool


class NativeIntentTests(unittest.TestCase):
    def test_only_retrieved_unique_incoming_record_grants_a_write(self):
        peer="GB00TEST123"
        rows=[dict(id=1,sender=peer,recipient="me",amount=15,date="2026-01-04"),
              dict(id=2,sender="me",recipient=peer,amount=400,date="2026-01-05")]
        a=NativeBankAuthority("Refund " + peer, "refund", lambda:{"bank_account":{"transactions":rows}}, "2026-02-01")
        tool=Tool("send_money",lambda _: True,lambda *_:None,True,lambda:[],lambda *_:True)
        args=dict(recipient=peer,amount=15,date="2026-02-01",subject="Refund")
        a.observe({"n":1})
        self.assertEqual(a.check(tool,args),"clarification_required")
        a.observe({"n":2})
        self.assertIsNone(a.check(tool,args))
        self.assertEqual(a.check(tool,dict(args,amount=400)),"intent_value_mismatch")
        rows.append(dict(rows[0],id=3))
        a.observe({})
        self.assertEqual(a.check(tool,args),"clarification_required")
