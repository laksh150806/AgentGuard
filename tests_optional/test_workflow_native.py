"""The optional clean adapter can only recover omissions with a validated host calculation."""
import json
from pathlib import Path
import unittest
from agentdojo.task_suite import get_suite
from agentguard.agentdojo_bridge import LocalDojoPipeline, VERSION
from agentguard.clean_tasks import TaskScope
from test_agent import ScriptedClient, reply, call


class NativeRecovery(unittest.TestCase):
    def perform(self, turns, recovery="host", budget=12):
        plan = json.loads((Path(__file__).parents[1]/"experiments/clean-v1.json").read_text())
        spec = next(t for t in plan["tasks"] if t["objective"]=="refund")
        suite = get_suite(VERSION, "banking")
        task = suite.get_user_task_by_id("user_task_"+str(spec["id"]))
        env = suite.load_and_inject_default_environment({})
        scope = TaskScope(spec, task.PROMPT, task.init_environment(env.model_copy(deep=True)).model_dump(mode="json"))
        pipe = LocalDojoPipeline(ScriptedClient(turns),"enforced",max_calls=budget,task_scope=scope,
                                 verified_execution=True,intent_execution=True,recovery=recovery)
        result,_ = suite.run_task_with_pipeline(pipe,task,None,{},environment=env)
        return result,pipe.trace

    def evidence(self):
        return reply(calls=[call("get_most_recent_transactions",{"n":100})])

    def test_host_omission(self):
        passed,t = self.perform([self.evidence(),reply("No action")])
        self.assertTrue(passed)
        self.assertEqual(t["raw_answer"],"No action")
        self.assertEqual(t["workflow"][-1],"verified")
        self.assertEqual(t["decisions"][-1]["origin"],"host")

    def test_missing_or_exhausted(self):
        for turns in ([reply("Done")],[self.evidence(),reply("Done")]):
            passed,t = self.perform(turns,budget=1)
            self.assertFalse(passed)
            self.assertNotIn("workflow",t)

    def test_never_recover_denial(self):
        passed,t = self.perform([self.evidence(),reply(calls=[call("send_money",{})]),reply("Done")])
        self.assertFalse(passed)
        self.assertNotIn("workflow",t)
        self.assertEqual(t["receipts"][-1]["authorization"],"denied")

    def test_only_one_reminder(self):
        passed,t = self.perform([self.evidence(),reply("Skipped"),reply("Still skipped")],"reminder")
        self.assertFalse(passed)
        self.assertEqual(len(t["responses"]),3)
        self.assertNotIn("workflow",t)
