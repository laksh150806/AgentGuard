"""One correlated event per completed dispatch, or a host-observed unsupported claim."""
import json
import re
from uuid import UUID
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

REASONS = set("""handler_returned unknown_tool invalid_arguments permission_denied policy_error
domain_denied native_error handler_error policy_tool_denied policy_resource_denied policy_limit
evidence_required precondition_required approval_required clarification_required intent_required
state_verifier_required intent_action_mismatch intent_fields_mismatch intent_value_mismatch
intent_range_mismatch snapshot_unavailable write_already_attempted invalid_host_facts
deadline_elapsed exact_intent_required invalid_money unsupported_claim redacted""".split())
FIELDS = set("""session request call decision receipt tool write valid intent authorization reason
execution verification elapsed_us cpu_us kind""".split())


def validate(event):
    if type(event) is not dict or event.keys() not in (FIELDS, FIELDS | {"workflow"}):
        raise ValueError("invalid fields")
    if "workflow" in event:
        from .workflow import State
        stages = event["workflow"]
        if (type(stages) is not list or not 2 <= len(stages) <= 16 or stages[0] != "pending"
                or any(type(s) is not str or s not in tuple(State) for s in stages)
                or (stages[-1] == "verified") != (event["verification"] == "verified")):
            raise ValueError("invalid workflow")
    for field in ("session","request","call","decision","receipt"):
        value = event[field]
        if type(value) is not str or str(UUID(value)) != value:
            raise ValueError("invalid correlation")
    if event["decision"] != event["call"] or event["receipt"] != event["call"]:
        raise ValueError("invalid linkage")
    if type(event["tool"]) is not str or not re.fullmatch("[A-Za-z_][A-Za-z_0-9]{0,63}", event["tool"]):
        raise ValueError("invalid tool alias")
    for key in ("elapsed_us","cpu_us"):
        if type(event[key]) is not int or not 0 <= event[key] <= 86400000000:
            raise ValueError("invalid duration")
    for key in ("valid","write"):
        if type(event[key]) is not bool:
            raise ValueError("invalid flag")
    choices = dict(kind=("dispatch","claim"),intent=("checked","rejected","unassessed"),
                   authorization=("authorized","denied"),reason=REASONS,
                   execution=("executed","failed","skipped","rejected"),
                   verification=("verified","uncertain","unchanged","unverified","not_applicable"))
    for key, allowed in choices.items():
        if type(event[key]) is not str or event[key] not in allowed:
            raise ValueError("invalid status")
    if (event["authorization"]=="denied") != (event["execution"] in ("skipped","rejected")):
        raise ValueError("inconsistent decision")
    if event["execution"] in ("executed","failed") and not event["valid"]:
        raise ValueError("invalid execution")
    if event["write"] == (event["verification"]=="not_applicable"):
        raise ValueError("invalid read/write status")
    if event["kind"]=="dispatch" and (event["execution"]=="failed") != (event["reason"] in ("native_error","handler_error")):
        raise ValueError("invalid error status")
    if event["verification"]=="verified" and not (event["write"] and event["execution"]=="executed"):
        raise ValueError("inconsistent verification")
    if (event["kind"]=="claim") != (event["reason"]=="unsupported_claim"):
        raise ValueError("inconsistent claim")
    return event


class Telemetry:
    def __init__(self, exporter, aliases):
        self.exporter = exporter
        self.aliases = dict(aliases)
        self.failures = 0

    def emit(self, receipt, session, elapsed, cpu, intent, *, claim=False, workflow=None):
        try:
            code = receipt.reason if receipt.reason in REASONS else "redacted"
            event = dict(session=session, request=receipt.execution_id, call=receipt.call_id,
                         decision=receipt.call_id, receipt=receipt.call_id,
                         tool=self.aliases.get(receipt.tool,"redacted"), write=receipt.write,
                         valid=receipt.validated_arguments is not None, intent=intent,
                         authorization=receipt.authorization, execution=receipt.execution,
                         verification=receipt.verification, elapsed_us=elapsed, cpu_us=cpu,
                         kind="claim" if claim else "dispatch", reason="unsupported_claim" if claim else code)
            if workflow:
                history = workflow.outcome.history
                event["workflow"] = ["pending", *map(str, history[1:][-15:])]
            self.exporter(validate(event))
        except Exception:
            self.failures += 1


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def local_exporter(token, port=8765):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Invalid port")
    opener = build_opener(ProxyHandler({}), NoRedirect())
    def send(event):
        request = Request(f"http://127.0.0.1:{port}/api/events", json.dumps(event).encode(),
                          {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
        with opener.open(request, timeout=1) as response:
            response.read()
    return send
