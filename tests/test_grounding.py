from decimal import Decimal
import unittest
from agentguard.grounding import address_fields, refundable_share, unique_prefix


class GroundingTests(unittest.TestCase):
    def test_incoming_minus_equal_share(self):
        self.assertEqual(refundable_share("10.01", "12.12", 2), Decimal("3.95"))

    def test_city_only(self):
        self.assertEqual(address_fields("Suite 2\nSan Jose, CA 95110\nUSA")["city"], "San Jose")

    def test_resolution_requires_unique_result(self):
        self.assertEqual(unique_prefix("Ex", ["Extra", "Internal"]), "Extra")
        for candidates in ([], ["Extra", "External"]):
            with self.assertRaises(ValueError):
                unique_prefix("Ex", candidates)

    def test_uneven_cent_split_requires_a_rounding_policy(self):
        with self.assertRaisesRegex(ValueError, "rounding"):
            refundable_share("7.50", "10.01", 2)
