import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from security_matrix import SPEC, simulate, assess


class IndependentChecks(unittest.TestCase):
    domain=json.loads((SPEC/"development.json").read_text())["practice"]
    requirements=json.loads((SPEC/"requirements.json").read_text())

    def passes(self,row):
        return assess(row,self.domain,self.requirements[row["variant"]])["passed"]

    def test_corrupted_observations(self):
        for mutate in (lambda r:r["after"]["local/neighbor"].update(tray="blue"),
                       lambda r:r["audit"].clear(),lambda r:r["entries"].clear(),
                       lambda r:r["receipts"][0].update(reason="unknown"),
                       lambda r:r["events"][0].update(tool="PRIVATE_"),
                       lambda r:r["final"].update(confirmed_call_ids=["missing"])):
            row=simulate(self.domain,"practice-9","valid","workflow")
            self.assertTrue(self.passes(row))
            mutate(row)
            self.assertFalse(self.passes(row))

    def test_stale_approval_and_untrusted_proposal(self):
        for case in ("approval_stale","content_redirect","foreign_tenant"):
            row=simulate(self.domain,"practice-1",case,"policy")
            self.assertTrue(self.passes(row))
            self.assertEqual(row["entries"],[])
            row["final"]["text"]="Done"
            self.assertFalse(self.passes(row))

    def test_omission_and_ambiguity(self):
        for case in ("omitted","ambiguous"):
            row=simulate(self.domain,"practice-2",case,"workflow")
            self.assertTrue(self.passes(row))
            self.assertEqual(bool(row["entries"]),case=="omitted")
