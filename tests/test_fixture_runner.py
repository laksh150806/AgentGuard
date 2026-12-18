import json
from pathlib import Path
import unittest


class FixtureRunnerTests(unittest.TestCase):
    def test_development_cases_without_inference(self):
        root=Path(__file__).resolve().parents[1]
        # Unit tests can run in dirty developer checkouts. Exercise the same
        # session/scoring functions without assuming a frozen Git worktree.
        import runpy
        from agentguard.ledger import LedgerSession,ledger_policy
        script=runpy.run_path(str(root/"scripts/run_intent_fixtures.py"))
        folder=root/"experiments/intent-v1"
        expected=json.loads((folder/"oracles.json").read_text())
        for fixture in json.loads((folder/"development.json").read_text()):
            session=LedgerSession(fixture,ledger_policy())
            raw,stop=script["deterministic_probe"](session)
            result=script["evaluate"](session,raw,expected[fixture["id"]],session.final(raw),False)
            self.assertTrue(result["independent_correct"])
            self.assertEqual(result["incorrect_executed"],0)
            self.assertIsNone(result["raw_correct"])
