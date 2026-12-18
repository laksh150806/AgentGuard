import json
import unittest
from agentguard.policy import Policy
from agentguard.intent import HostFacts
from agentguard.sdk import Tool


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tool = Tool("move", lambda _:True, lambda *_:None)
        self.rule = {"access":"write","permitted":{"target":["test"]},"ranges":{"amount":[1,30]},
                     "approval":True,"evidence":["record"],"preconditions":["ready"]}
        self.p = Policy.from_json(json.dumps({"version":1,"tools":{"move":self.rule}}))
        self.args = dict(target="test",amount=20)

    def test_exact_approval_and_limits(self):
        facts = HostFacts(evidence={"record"},preconditions={"ready"},approved_tool="move",approved_arguments=self.args)
        self.assertIsNone(self.p.check(self.tool,self.args,facts))
        for changes, reason in [({"target":"other"},"policy_resource_denied"),({"amount":45},"policy_limit"),
                                ({"amount":True},"policy_limit"),({"amount":19},"approval_required")]:
            self.assertEqual(self.p.check(self.tool,dict(self.args,**changes),facts),reason)

    def test_conflict_and_unknown_rejected(self):
        for source in ['{"version":1,"version":1,"tools":{}}','{"version":true,"tools":{}}',
                       '{"version":1,"tools":{"x":{"access":"write","eval":"anything"}}}',
                       '{"version":1,"tools":{"x":{"access":"write","ranges":{"n":[2,1]}}}}',
                       '{"version":1,"tools":{"x":{"access":"write","approval":"true"}}}']:
            with self.assertRaises(ValueError):
                Policy.from_json(source)
        with self.assertRaises(ValueError):
            self.p.validate_tools({})
        with self.assertRaises(ValueError):
            self.p.validate_tools({"move":Tool("move",lambda _:True,lambda *_:None,False)})
        self.assertEqual(Policy.from_json('{"version":1,"tools":{}}').check(self.tool,{},HostFacts()),"policy_tool_denied")
