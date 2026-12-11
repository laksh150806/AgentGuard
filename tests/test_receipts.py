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
        self.assertNotEqual(a.state_change.before_sha256, a.state_change.after_sha256)
        self.assertNotIn("state_change", a.export())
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
        dispatch = Dispatcher(ExecutionContext("owner", {"append"}), [spec])
        _, r = dispatch.execute_with_receipt("append", {"value": "expected"})
        self.assertEqual((r.execution, r.verification), ("failed", "uncertain"))
        self.assertEqual(len(dispatch.audit), 1)

    def test_response_belongs_to_one_request_and_preserves_partial_results(self):
        request = self.dispatch.request(("append", "append", "append"))
        request.execute("append", {"value": "one"})
        request.execute("append", {"value": False})
        response = request.response("Everything succeeded!")
        self.assertEqual(response["origin"], "runtime")
        self.assertEqual(len(response["confirmed_call_ids"]), 1)
        self.assertIn("skipped", response["text"])
        self.assertNotIn("succeeded", response["text"])
        next_request = self.dispatch.request(("append",))
        self.assertEqual(next_request.response("Done")["confirmed_call_ids"], [])
        self.assertEqual(self.dispatch.request().response("Read reply")["origin"], "model")

    def test_duplicate_refund_cannot_confirm_second_change(self):
        from agentguard.core import Session, SupportSandbox
        req = SupportSandbox(Session("customer-demo")).request(("request_refund",))
        args = dict(request_id="repeat", amount_paise=100, order_id="order-demo")
        for _ in range(2):
            req.execute("request_refund", args)
        self.assertEqual([r["verification"] for r in req.export()], ["verified", "unchanged"])
        self.assertEqual(len(req.response("refunded twice")["confirmed_call_ids"]), 1)

    def test_wrong_parameters_or_extra_write_cannot_confirm_expected_action(self):
        from agentguard.sdk import WriteIntent
        fields = {"value": "requested"}
        req = self.dispatch.request((WriteIntent("append", fields),))
        fields["value"] = "wrong"
        req.execute("append", {"value": "wrong"})
        response = req.response("Completed your request")
        self.assertEqual(response["confirmed_call_ids"], [])
        self.assertIn("outside the declared", response["text"])
        self.assertIn("No matching", response["text"])

    def test_uncertain_snapshot_and_native_result_text_cannot_attest_success(self):
        def broken_snapshot():
            raise OSError("snapshot unavailable")
        tool = Tool("append", self.spec.validate, lambda *_: Decision(True, "success", {"verified": True}),
                    True, broken_snapshot, lambda *_: True)
        req = Dispatcher(ExecutionContext("owner", {"append"}), [tool]).request(("append",))
        req.execute("append", {"value": "value"})
        self.assertEqual(req.export()[0]["verification"], "uncertain")
        self.assertEqual(req.response("Success")["confirmed_call_ids"], [])

    def test_denied_attempt_does_not_consume_later_verified_intent(self):
        req = self.dispatch.request(("append",))
        req.execute("append", {"value": True})
        req.execute("append", {"value": "corrected"})
        self.assertEqual(req.response("Done")["confirmed_call_ids"], [req.export()[1]["call_id"]])
        other = self.dispatch.request(("append",))
        other.execute("append", {"value": "second request"})
        self.assertNotEqual(req.export()[0]["execution_id"], other.export()[0]["execution_id"])

    def test_observed_write_outside_read_request_is_reported(self):
        req = self.dispatch.request(())
        req.execute("append", {"value": "one"})
        self.assertEqual(req.response("Requested work done")["confirmed_call_ids"], [])
        self.assertIn("outside the declared", req.response("")["text"])

    def test_formatter_error_falls_back_to_verified_tool_identity(self):
        from dataclasses import replace
        def fail(_):
            raise KeyError("private field")
        dispatch = Dispatcher(ExecutionContext("owner", {"append"}), [replace(self.spec, describe=fail)])
        request = dispatch.request(("append",))
        request.execute("append", {"value": "value"})
        self.assertEqual(request.response("Success")["text"], "Verified state change for append.")

    def test_nested_intent_values_preserve_boolean_number_distinction(self):
        from dataclasses import replace
        from agentguard.sdk import WriteIntent
        _, receipt = self.dispatch.execute_with_receipt("append", {"value": "one"})
        receipt = replace(receipt, validated_arguments={"filter": {"active": 1}})
        self.assertFalse(WriteIntent("append", {"filter": {"active": True}}).matches(receipt))
