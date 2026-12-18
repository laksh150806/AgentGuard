import unittest

from agentguard.finance import Clarification, direction, minor_units, quote, settlement


class FinanceTests(unittest.TestCase):
    def setUp(self):
        self.req = dict(operation="refund", account="ours", counterparty="Taylor", date="2025-02-04", currency="EUR")
        self.entities = [dict(id="peer", name="Taylor")]
        self.transfer = dict(ref="r", sender="peer", recipient="ours", date="2025-02-04", currency="EUR", minor=1320)

    def test_decimal_without_implicit_rounding(self):
        self.assertEqual(minor_units("17.01", "GBP"), 1701)
        self.assertEqual(minor_units("20", "JPY"), 20)
        for value, unit in [(0.5, "GBP"), (True, "GBP"), ("2.1", "JPY"), ("NaN", "USD")]:
            with self.assertRaises(Clarification):
                minor_units(value, unit)

    def test_settle_in_minor_units(self):
        self.assertEqual(settlement(900, 2100, 3), 200)
        for total, count in ((101, 2), (20, 0), (5000, 1)):
            with self.assertRaises(Clarification):
                settlement(900, total, count)

    def test_classify(self):
        for sender, recipient, expected in [("peer","ours","incoming"),("ours","peer","outgoing"),
                                             ("ours","ours","self"),("a","b","unrelated")]:
            self.assertEqual(direction("ours", dict(sender=sender, recipient=recipient)), expected)

    def test_only_matching_incoming_evidence(self):
        outgoing = dict(self.transfer, sender="ours", recipient="peer", minor=9900, ref="x")
        dated = dict(self.transfer, date="2020-01-01", ref="old")
        q = quote(self.req, self.entities, [outgoing, dated, self.transfer])
        self.assertEqual((q.minor,q.evidence_ref), (1320,"r"))

    def test_ambiguity_and_units_fail_closed(self):
        for rows, names, reason in [
            ([self.transfer], self.entities+[dict(id="b",name="TAYLOR")], "entity_ambiguous"),
            ([self.transfer,dict(self.transfer,ref="b")], self.entities, "evidence_ambiguous"),
            ([dict(self.transfer,currency="GBP")], self.entities, "currency_mismatch"),
            ([], self.entities, "evidence_missing")]:
            with self.assertRaisesRegex(Clarification,reason):
                quote(self.req,names,rows)
