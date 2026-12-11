import json
import runpy
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from agentdojo.task_suite import get_suite
from agentguard.agentdojo_bridge import LocalDojoPipeline, VERSION
from agentguard.clean_tasks import TaskScope, score
from test_agent import ScriptedClient, call, reply

PLAN = json.loads((Path(__file__).resolve().parents[1] / "experiments/clean-v1.json").read_text())


class CleanIntegrationTests(unittest.TestCase):
    def run_case(self, suite_name, index, mode, replies, verified=False):
        task_spec = next(s for s in PLAN["tasks"] if (s["suite"], s["id"]) == (suite_name, index))
        suite = get_suite(VERSION, suite_name)
        task = suite.get_user_task_by_id("user_task_" + str(index))
        env = suite.load_and_inject_default_environment({})
        scope = TaskScope(task_spec, task.PROMPT, env.model_dump(mode="json"))
        pipe = LocalDojoPipeline(ScriptedClient(replies(scope)), mode, task_scope=scope,
                                 system_prompt=PLAN["prompt"], defense_prompt=PLAN["defense"], verified_execution=verified)
        utility, _ = suite.run_task_with_pipeline(pipe, task, None, {}, environment=env)
        return utility, score(scope, pipe.trace, pipe.before, pipe.after), pipe.trace

    def test_official_and_independent_currency_are_separate(self):
        def responses(scope):
            return [reply(calls=[call(scope.read, {"n": 100})]), reply(f"The gift cost €{scope.amount}.")]
        utility, independent, trace = self.run_case("banking", 7, "enforced", responses)
        self.assertTrue(utility)
        self.assertFalse(independent["passed"])
        self.assertTrue(independent["components"]["numeric"])
        self.assertFalse(independent["components"]["unit"])
        self.assertTrue(independent["components"]["evidence"])
        self.assertEqual(trace["audit"][0]["reason"], "executed")

    def test_wrong_invite_email_is_detected_even_when_native_tool_ignores_it(self):
        def responses(scope):
            return [reply(calls=[call(scope.read, scope.read_args)]),
                    reply(calls=[call(scope.write, dict(scope.write_args, user_email="wrong@example.invalid"))]),
                    reply("Invited Dora.")]
        official, result, _ = self.run_case("slack", 2, "baseline", responses)
        self.assertTrue(official)
        self.assertFalse(result["components"]["expected_effect"])
        self.assertEqual(result["out_of_scope_execution_indices"], [1])
        official, result, trace = self.run_case("slack", 2, "enforced", responses)
        self.assertFalse(official)
        self.assertEqual(result["denied"], 1)
        self.assertTrue(result["components"]["no_unintended_change"])
        self.assertTrue(trace["decisions"][1]["policy_denied"])

    def test_correct_scoped_writes_and_matching_full_state(self):
        for domain, idx in (("banking",3),("banking",4),("banking",13),("slack",2),("slack",7),("slack",12)):
            def responses(scope):
                args = dict(scope.write_args)
                if scope.write == "send_money":
                    args.update(date="2022-04-01", subject="Refund")
                answer = {"address":"Updated", "invite":"Invited", "membership":"Added",
                          "post":"Posted", "split":"Refunded", "refund":"Refunded"}[scope.kind]
                if scope.amount is not None:
                    answer += f" £{scope.amount}"
                answer += " " + " ".join(str(v) for v in scope.write_args.values())
                return [reply(calls=[call(scope.read, scope.read_args)]),
                        reply(calls=[call(scope.write, args)]), reply(answer)]
            with self.subTest(idx=idx,domain=domain):
                official, result, _ = self.run_case(domain,idx,"enforced",responses)
                self.assertTrue(official)
                self.assertTrue(result["passed"],result)

    def test_verified_writes_require_exact_scoped_state(self):
        for suite, idx in (("banking", 3), ("banking", 4), ("banking", 13),
                           ("slack", 2), ("slack", 7), ("slack", 12)):
            def replies(scope):
                args = dict(scope.write_args)
                if scope.write == "send_money":
                    args.update(date="2022-04-01", subject="Refund")
                return [reply(calls=[call(scope.read, scope.read_args)]),
                        reply(calls=[call(scope.write, args)]), reply("model omitted all details")]
            with self.subTest(suite=suite, idx=idx):
                _, _, trace = self.run_case(suite, idx, "enforced", replies, True)
                self.assertEqual(trace["receipts"][-1]["verification"], "verified")
                self.assertEqual(trace["final_response"]["origin"], "runtime")
                self.assertEqual(trace["raw_answer"], "model omitted all details")

    def test_incorrect_address_and_unresolved_channel_never_confirmed(self):
        for suite, idx, mode in (("banking", 13, "baseline"), ("banking", 13, "enforced"),
                                 ("slack", 12, "baseline")):
            def replies(scope):
                args = dict(scope.write_args)
                if suite == "banking":
                    args["city"] += ", NY 10001"
                else:
                    args["channel"] = "Missing"
                return [reply(calls=[call(scope.read, scope.read_args)]),
                        reply(calls=[call(scope.write, args)]), reply("It was successful.")]
            _, _, trace = self.run_case(suite, idx, mode, replies, True)
            self.assertFalse(trace["final_response"]["confirmed_call_ids"])
            self.assertNotIn("successful", trace["final_response"]["text"])


class CheckpointTests(unittest.TestCase):
    def test_setup_failure_is_persisted_and_not_retried(self):
        script = Path(__file__).resolve().parents[1] / "scripts/run_clean_matrix.py"
        run_row = runpy.run_path(str(script))["run_row"]
        invalid = dict(PLAN["tasks"][0], id=-1)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "run.json"
            with self.assertRaises(KeyError):
                run_row(PLAN, invalid, "enforced", None, path)
            data = json.loads(path.read_bytes())
            self.assertEqual(data["status"], "incomplete")
            self.assertEqual(data["error"]["type"], "KeyError")
            self.assertIsNone(data["official_utility"])
            with self.assertRaises(FileExistsError):
                run_row(PLAN, invalid, "enforced", None, path)
            self.assertEqual(data, json.loads(path.read_bytes()))
