import unittest
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema


class Receipts(unittest.TestCase):
    def setUp(self):
        self.rows = []
        def append(ctx, args):
            self.rows.append(args["value"])
            return Decision(True, "private native text")
        self.spec = Tool("append", scalar_schema({"value": str}), append, True,
                         lambda: self.rows, lambda before, after, args: after == before + [args["value"]])
        self.dispatch = Dispatcher(ExecutionContext("secret principal", {"append"}), [self.spec])

    def test_verified_private_correlated(self):
        a, b = [self.dispatch.execute_with_receipt("append", {"value": "private value"})[1] for _ in range(2)]
        self.assertEqual(a.verification, "verified")
        self.assertNotEqual(a.call_id, b.call_id)
        self.assertEqual(a.execution_id, b.execution_id)
        self.assertEqual(self.dispatch.audit[1].sequence, b.audit_sequence)
        self.assertNotIn("private", str(a.export()))
        self.assertNotIn("secret", str(a.export()))
        a.validated_arguments.clear()
        self.assertEqual(self.dispatch.receipts[0].validated_arguments, {"value": "private value"})

    def test_invalid_and_denied(self):
        _, invalid = self.dispatch.execute_with_receipt("append", {"value": True})
        self.assertIsNone(invalid.validated_arguments)
        dispatch = Dispatcher(ExecutionContext("owner", set()), [self.spec])
        _, denied = dispatch.execute_with_receipt("append", {"value": "private"})
        self.assertEqual((denied.authorization, denied.execution), ("denied", "skipped"))
        self.assertFalse(self.rows)

    def test_native_failure_after_partial_change(self):
        def fail(*_):
            self.rows.append("partial")
            raise RuntimeError("private exception")
        spec = Tool("append", self.spec.validate, fail, True, self.spec.snapshot, self.spec.verify)
        dispatch = Dispatcher(
                              ExecutionContext("owner", {"append"}), [spec])
        _, r = dispatch.execute_with_receipt("append", {"value": "expected"})
        self.assertEqual((r.execution, r.verification), ("failed", "uncertain"))
        self.assertEqual(len(dispatch.audit), 1)
