import unittest
from agentguard.sdk import Dispatcher, ExecutionContext, Tool, Decision
from agentguard.telemetry import Telemetry


class TelemetryTests(unittest.TestCase):
    def test_private_context_and_payload(self):
        events = []
        d = Dispatcher(ExecutionContext("private",{"private"}),[Tool("private",lambda _:True,
            lambda *_:Decision(True,"private","private"))],telemetry=Telemetry(events.append,{}))
        req=d.request()
        req.execute("private",{"password":"private"})
        req.report_unsupported_claim(req.export()[0]["call_id"])
        self.assertEqual(len(events),2)
        self.assertNotIn("private",str(events))
        self.assertEqual(events[0]["call"],events[1]["receipt"])

    def test_outage_does_not_retry_or_grant(self):
        writes=[]
        def broken(_):
            raise OSError()
        def write(*args):
            writes.append(1)
            return Decision(True,"done")
        t=Telemetry(broken,{})
        d=Dispatcher(ExecutionContext("a",{"x"}),[Tool("x",lambda _:True,write)],telemetry=t)
        self.assertTrue(d.execute("x",{}).allowed)
        self.assertFalse(d.execute("other",{}).allowed)
        self.assertEqual((writes,t.failures),([1],2))
