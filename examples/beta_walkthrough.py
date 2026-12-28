"""Run beside workflow.py after installation. Uses disposable local data only."""
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import Request, ProxyHandler, build_opener

from agentguard import State, Telemetry, Workflow, local_exporter
from agentguard.admin import provision, read_tokens
from agentguard.monitor import Monitor, Store
from agentguard.telemetry import NoRedirect
from workflow import register


@contextmanager
def monitoring(directory):
    with Monitor(Store(directory/"monitor.db"), None, 0, token_file=directory/"tokens.json") as service:
        worker = Thread(target=service.serve_forever, args=(0.05,))
        worker.start()
        try:
            yield service.server_port
        finally:
            service.shutdown()
            worker.join()


def audit(port, token):
    request = Request(f"http://127.0.0.1:{port}/api/events",
                      headers={"Authorization":"Bearer "+token})
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=3) as response:
        return json.load(response)


def exercise(port, ingest):
    telemetry = Telemetry(local_exporter(ingest, port), {"archive":"archive"})
    receipts = []
    for proposed in ("sample", "different"):
        request, approval, rows = register(telemetry)
        operation = Workflow(request, "archive", {"item":"sample"})
        waiting = operation.run()
        if waiting.state != State.APPROVAL or rows:
            raise RuntimeError("Approval boundary failed")
        approval.update(item="sample")  # Simulated host decision fixed independently of proposal.
        result = operation.run({"item":proposed})
        expected = proposed == "sample"
        if result.state != (State.VERIFIED if expected else State.DENIED) or rows != (["sample"] if expected else []):
            raise RuntimeError("Unexpected execution")
        receipts.append(result.receipt.export())
    if telemetry.failures:
        raise RuntimeError("Delivery failed. Inspect state without replaying writes.")
    return receipts


def main():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        provision(root, "synthetic")
        keys = {role:key for key, (_,role) in read_tokens(root/"tokens.json").items()}
        with monitoring(root) as port:
            receipts = exercise(port, keys["ingest"])
            events = audit(port, keys["read"])
            for receipt in receipts:
                matches = [e for e in events if e["call"] == receipt["call_id"]]
                if len(matches) != 1 or matches[0]["authorization"] != receipt["authorization"]:
                    raise RuntimeError("Missing or inconsistent audit event")
                print(json.dumps(receipt))
            print("Local audit events",len(events))


if __name__ == "__main__":
    main()
