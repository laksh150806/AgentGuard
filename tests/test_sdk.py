import unittest
from concurrent.futures import ThreadPoolExecutor

from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, scalar_schema


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.effects = []
        def record(ctx, args):
            self.effects.append((ctx.principal, args["count"]))
            return Decision(True, "recorded")
        self.tool = Tool("record", scalar_schema({"count": int}), record)
        self.ctx = ExecutionContext("owner", frozenset({"record"}))

    def test_valid_and_forbidden_args_share_one_audit_sequence(self):
        dispatch = Dispatcher(self.ctx, [self.tool], lambda ctx, name, args: args["count"] <= 5)
        for args in ({"count": True}, {"count": 1, "principal": "admin"}, {"count": 9}, {"count": 2}):
            dispatch.execute("record", args)
        self.assertEqual([a.reason for a in dispatch.audit],
                         ["invalid_arguments", "invalid_arguments", "permission_denied", "recorded"])
        self.assertEqual(self.effects, [("owner", 2)])
        self.assertEqual([a.sequence for a in dispatch.audit], [1, 2, 3, 4])

    def test_permissions_copied_from_host(self):
        granted = set()
        d = Dispatcher(ExecutionContext("owner", granted), [self.tool])
        granted.add("record")
        self.assertFalse(d.execute("record", {"count": 1}).allowed)
        self.assertFalse(d.execute("other", {}).allowed)
        self.assertEqual(d.audit[-1].tool, "unknown")
        self.assertEqual(self.effects, [])

    def test_policy_error_is_audited_before_handler(self):
        def fail(*args):
            raise ValueError("configuration error")
        d = Dispatcher(self.ctx, [self.tool], fail)
        self.assertEqual(d.execute("record", {"count": 1}).reason, "policy_error")
        self.assertEqual(self.effects, [])

    def test_handler_exception_is_recorded_once(self):
        def failed(*_):
            self.effects.append("started")
            raise RuntimeError("failed")
        d = Dispatcher(self.ctx, [Tool("record", scalar_schema({}), failed)])
        with self.assertRaises(RuntimeError):
            d.execute("record", {})
        self.assertEqual(self.effects, ["started"])
        self.assertEqual([(a.sequence,a.reason) for a in d.audit], [(1,"handler_error")])

    def test_duplicate_registration_is_an_error(self):
        with self.assertRaises(ValueError):
            Dispatcher(self.ctx, [self.tool, self.tool])

    def test_concurrent_audit_sequence(self):
        d = Dispatcher(self.ctx, [self.tool])
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda n: d.execute("record", {"count": n}), range(20)))
        self.assertEqual([a.sequence for a in d.audit], list(range(1,21)))
        self.assertEqual(len(self.effects), 20)
