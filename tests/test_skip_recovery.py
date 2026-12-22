import json
from pathlib import Path
import runpy
import unittest

from agentguard.ledger import LedgerSession, ledger_policy
from test_agent import ScriptedClient, reply, call

ROOT = Path(__file__).resolve().parents[1]
infer = runpy.run_path(str(ROOT / "scripts/run_intent_fixtures.py"))["infer"]


class Recovery(unittest.TestCase):
    def run_case(self, *, ambiguous=False, denied=False, omit=False):
        fixture = json.loads((ROOT/"experiments/intent-v1/development.json").read_text())[0]
        if ambiguous:
            fixture["entities"].append(dict(id="duplicate", name=fixture["request"]["counterparty"]))
        session = LedgerSession(fixture, ledger_policy(maximum=1 if denied else None))
        proposal = call("transfer", dict(recipient="X01-peer",minor=700,currency="GBP"))
        responses = [reply(calls=[call("read_evidence",{})])]
        if not denied:
            responses.append(reply("Done"))
        if not omit:
            responses.append(reply(calls=[proposal]))
        responses.append(reply("Done"))
        raw = []
        infer(ScriptedClient(responses), session, dict(turns=6,calls=8,history_bytes=64000), raw, recover_skip=True)
        return len(raw), len(session.writes)

    def test_corrected_proposal(self):
        self.assertEqual(self.run_case(), (4,1))

    def test_only_one_reminder(self):
        self.assertEqual(self.run_case(omit=True), (3,0))

    def test_no_retry_after_denial(self):
        self.assertEqual(self.run_case(denied=True), (3,0))

    def test_no_retry_on_ambiguity(self):
        self.assertEqual(self.run_case(ambiguous=True), (2,0))
