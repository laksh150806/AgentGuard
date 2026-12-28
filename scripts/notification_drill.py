"""Synthetic monitor alert delivery exercise. No GitHub, email or external services."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/"src"), str(root/"examples")]
from agentguard import Dispatcher, ExecutionContext, Telemetry, local_exporter
from agentguard.admin import provision, read_tokens
from agentguard.telemetry import NoRedirect
from beta_walkthrough import audit, monitoring


def alerts(port, token, index=None):
    request = Request(f"http://127.0.0.1:{port}/api/alerts",
                      None if index is None else json.dumps({"id":index}).encode(),
                      {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=3) as reply:
        return json.load(reply)


def run():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        provision(directory, "drill")
        keys = {role:key for key, (_,role) in read_tokens(directory/"tokens.json").items()}
        with monitoring(directory) as port:
            assert not alerts(port, keys["read"])
            sink = Telemetry(local_exporter(keys["ingest"], port), {})
            host = Dispatcher(ExecutionContext("synthetic", set()), [], telemetry=sink)
            start = perf_counter()
            host.execute("unregistered_drill_tool", {})
            assert not sink.failures
            item, = alerts(port, keys["read"])
            elapsed = round((perf_counter()-start)*1000, 3)
            event, = audit(port, keys["read"])
            assert item["rule"] == "unexpected_tool" and item["acknowledged"] is None
            assert event["authorization"] == "denied" and event["execution"] == "skipped"
            assert json.loads(item["evidence"]) == [event["id"]]
            try:
                alerts(port, keys["read"], item["id"])
            except HTTPError as exc:
                exc.close()
                assert exc.code == 403
            else:
                raise AssertionError("Viewer acknowledged alert")
            assert alerts(port, keys["admin"], item["id"]) == {"acknowledged":True}
        with monitoring(directory) as port:
            restored, = alerts(port, keys["read"])
            assert restored["id"] == item["id"] and restored["acknowledged"] is not None
        return dict(scope="synthetic loopback HTTP, automated roles", rule=item["rule"],
                    execution=event["execution"], dispatch_to_first_read_ms=elapsed,
                    evidence_linked=True, viewer_ack_status=403, admin_ack_persisted=True,
                    github_delivery="untested", email_delivery="untested", human_handoff="untested")


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
