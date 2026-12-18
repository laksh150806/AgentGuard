import runpy
import unittest
from pathlib import Path


class IntegrationTests(unittest.TestCase):
    def test_six_recorded_policy_cases(self):
        script = Path(__file__).resolve().parents[1] / "examples/intent_policy.py"
        rows = runpy.run_path(str(script))["examples"]()
        self.assertEqual([r["decision"] for r in rows], ["recorded","intent_value_mismatch",
                         "clarification_required","policy_limit","approval_required","recorded"])
        self.assertEqual([len(r["final"]["confirmed_call_ids"]) for r in rows], [1,0,0,0,0,1])
        self.assertTrue(all(r["receipts"][-1]["execution"] == "skipped" for r in rows[1:5]))
