import unittest
from agentguard import WorkflowError, Workflow, Decision, Dispatcher, ExecutionContext, Authority, HostFacts, IntentContract, Tool
from agentguard.integrations import submit, ollama_response


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        def save(_, args):
            self.rows.append(args)
            return Decision(True,"done")
        tool = Tool("save",lambda a: True,save,snapshot=self.rows.copy,verify=lambda b,a,x: a==b+[x])
        authority = Authority(lambda: HostFacts(IntentContract("save",{"x":1})))
        self.request = Dispatcher(ExecutionContext("x",{"save"}),[tool],authority=authority).request(("save",))
        self.w = Workflow(self.request,"save",{"x":1})

    def test_invalid_envelope(self):
        for value in (None, {}, {"name":"save","arguments":None}, {"name":"other","arguments":{"x":1}}):
            with self.assertRaises(WorkflowError):
                submit(self.w,value)
        self.assertFalse(self.rows)

    def test_no_partial_batch(self):
        call = {"function":{"name":"save","arguments":{"x":1}}}
        with self.assertRaises(WorkflowError):
            ollama_response(self.w,{"done":True,"message":{"role":"assistant","tool_calls":[call,call]}})
        self.assertFalse(self.rows)

    def test_conflicting_redelivery(self):
        proposal = {"name":"save","arguments":{"x":1}}
        self.assertEqual(submit(self.w,proposal),submit(self.w,proposal))
        with self.assertRaises(WorkflowError):
            submit(self.w,dict(proposal,arguments={"x":2}))
        self.assertEqual(self.rows,[{"x":1}])
