import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import Request,urlopen
from urllib.error import HTTPError

from agentguard.monitor import Monitor,Store
from agentguard.telemetry import Telemetry
from agentguard.sdk import Dispatcher, ExecutionContext


class MonitorTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=tmp.name+"/test.db"
        self.store=Store(self.path)
        self.server=Monitor(self.store,{"a"*32:["one","admin"],"i"*32:["one","ingest"],
                            "b"*32:["two","admin"],"j"*32:["two","ingest"],"r"*32:["two","read"],"v"*32:["one","read"]},0)
        Thread(target=self.server.serve_forever,kwargs={"poll_interval":0.01},daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        events=[]
        Dispatcher(ExecutionContext("x",set()),[],telemetry=Telemetry(events.append,{})).execute("x",{})
        self.event=events[0]

    def api(self,token,path="events",body=None):
        req=Request("http://127.0.0.1:%s/api/%s"%(self.server.server_port,path),
                    None if body is None else json.dumps(body).encode(),
                    {"Authorization":"Bearer "+token*32,"Content-Type":"application/json"})
        try:
            with urlopen(req) as res:
                return json.load(res)
        except HTTPError as exc:
            exc.close()
            return exc.code

    def test_boundary(self):
        self.assertEqual(self.api("x"),401)
        self.assertEqual(self.api("i"),403)
        self.assertEqual(self.api("v",body=self.event),403)
        self.assertEqual(self.api("i",body=dict(self.event,password="bad")),400)
        self.assertFalse(self.api("i",body=self.event)["duplicate"])
        self.assertTrue(self.api("i",body=self.event)["duplicate"])
        self.assertEqual(self.api("r"),[])
        self.assertEqual(len(self.api("v","events?session="+self.event["session"])),1)
        self.assertEqual(len(Store(self.path).query("one",{})),1)
        self.assertEqual(self.api("a","events?limit=-3"),400)

    def test_concurrency_and_expiry(self):
        with ThreadPoolExecutor(4) as pool:
            rows=list(pool.map(lambda _: self.store.ingest("one",self.event),range(12)))
        self.assertEqual(sum(not r["duplicate"] for r in rows),1)
        with self.store.db() as db:
            db.execute("UPDATE events SET ts=0")
        self.store.prune()
        self.assertEqual(self.store.query("one",{}),[])

    def test_rate(self):
        self.server.rate=1
        self.assertEqual(self.api("a"),[])
        self.assertEqual(self.api("a"),429)

    def test_policy_lifecycle(self):
        source='{"version":1,"tools":{"record":{"access":"write"}}}'
        operation=dict(action="save",source=source)
        self.assertEqual(self.api("v","policies",operation),403)
        self.assertEqual(self.api("a","policies",dict(operation,source="{}")),400)
        first=self.api("a","policies",operation)["revision"]
        second=self.api("a","policies",dict(operation,source='{"version":1,"tools":{}}'))["revision"]
        self.assertEqual(self.api("r","policies")["versions"],[])
        self.assertEqual(self.api("a","policies")["active"],0)
        self.api("a","policies",dict(action="activate",revision=first,expected=0))
        self.assertEqual(self.api("a","policies",dict(action="activate",revision=second,expected=0)),400)
        self.api("a","policies",dict(action="activate",revision=second,expected=first))
        self.api("a","policies",dict(action="rollback",revision=first,expected=second))
        self.assertEqual(Store(self.path).management("one")["active"],first)
        self.assertEqual(len(self.api("a","policies")["changes"]),5)
        result=self.api("v","policies",dict(action="simulate",source=source,
                        proposal=dict(tool="record",write=True,arguments={})))
        self.assertEqual(result["reason"],"policy_match")

    def test_alerts_and_ack(self):
        from uuid import uuid4
        for i in range(3):
            key=str(uuid4())
            event=dict(self.event,call=key,receipt=key,decision=key)
            self.api("i",body=event)
        self.api("i",body=event)
        alerts=self.api("v","alerts")
        self.assertEqual(len(alerts),4)
        self.assertEqual(alerts[0]["rule"],"repeated_denial")
        self.assertEqual(self.api("r","alerts"),[])
        self.assertEqual(self.api("v","alerts",{"id":alerts[0]["id"]}),403)
        self.api("a","alerts",{"id":alerts[0]["id"]})
        self.assertTrue(self.api("a","alerts")[0]["acknowledged"])

    def test_invalid_configuration(self):
        for config in ({"denials":False},{"window_seconds":0},{"enabled":"failure_rate"},{"bad":3}):
            with self.assertRaises(ValueError):
                Store(self.path,alert_config=config)
        with self.assertRaises(ValueError):
            Monitor(self.store,{"short":["tenant","admin"]},0)

    def test_concurrent_sessions_and_pagination(self):
        def submit(_):
            dispatch=Dispatcher(ExecutionContext("demo",set()),[],
                                telemetry=Telemetry(lambda e:self.store.ingest("one",e),{}))
            dispatch.request().execute("unknown",{})
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(submit,range(12)))
        page=self.api("v","events?limit=7")
        next_page=self.api("v","events?before="+str(page[-1]["id"]))
        self.assertEqual(len(next_page),5)
        self.assertEqual(len({r["session"] for r in page+next_page}),12)

    def test_failure_threshold_and_claim(self):
        from agentguard.sdk import Tool
        store=Store(self.path,alert_config={"minimum_calls":1,"failure_percent":100})
        def fail(*args):
            raise RuntimeError("private")
        telemetry=Telemetry(lambda e:store.ingest("one",e),{})
        req=Dispatcher(ExecutionContext("demo",{"x"}),[Tool("x",lambda _:True,fail)],
                       telemetry=telemetry).request(("x",))
        req.execute("x",{})
        req.report_unsupported_claim(req.export()[0]["call_id"])
        self.assertEqual({r["rule"] for r in store.alerts("one")},{"uncertain","failure_rate","unsupported_claim"})

    def test_conflicting_retry_and_unknown_schema(self):
        self.api("i",body=self.event)
        self.assertEqual(self.api("i",body=dict(self.event,tool="different")),400)
        self.assertEqual(self.api("i",body=dict(self.event,verification="verified")),400)
        self.assertEqual(self.api("i",body=dict(self.event,authorization=None)),400)
        self.assertEqual(len(self.api("v")),1)

    def test_same_call_different_tenants(self):
        with ThreadPoolExecutor(2) as pool:
            replies=list(pool.map(lambda key:self.api(key,body=self.event),("i","j")))
        self.assertEqual([row["duplicate"] for row in replies],[False,False])
        first, = self.api("v","events?call="+self.event["call"])
        second, = self.api("r","events?call="+self.event["call"])
        self.assertNotEqual(first["id"],second["id"])
        self.assertEqual(self.api("r","events?tenant=one"),400)
        self.assertEqual(self.api("i",body=dict(self.event,tenant="two")),400)
        self.assertEqual(self.api("r","events?before="+str(second["id"])),[])
        self.assertTrue(self.api("j",body=self.event)["duplicate"])

    def test_cross_tenant_alert_acknowledgment(self):
        self.api("i",body=self.event)
        alert=self.api("a","alerts")[0]
        self.assertEqual(self.api("b","alerts"),[])
        self.assertEqual(self.api("b","alerts",{"id":alert["id"]}),400)
        self.assertEqual(self.api("v","alerts",{"id":alert["id"]}),403)
        self.assertIsNone(self.api("a","alerts")[0]["acknowledged"])
        self.assertTrue(self.api("a","alerts",{"id":alert["id"]})["acknowledged"])

    def test_policy_revision_not_transferable(self):
        body=dict(action="save",source='{"version":1,"tools":{}}')
        first=self.api("a","policies",body)["revision"]
        second=self.api("b","policies",body)["revision"]
        self.api("a","policies",dict(action="activate",revision=first,expected=0))
        self.api("b","policies",dict(action="activate",revision=second,expected=0))
        before=self.api("b","policies")
        for action in ("activate","rollback"):
            self.assertEqual(self.api("b","policies",dict(action=action,revision=first,expected=second)),400)
        self.assertEqual(self.api("b","policies"),before)
        self.assertEqual(self.api("a","policies")["active"],first)
