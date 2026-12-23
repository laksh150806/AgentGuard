"""Opt-in intent binding for the native synthetic banking adapter."""
from decimal import Decimal
import re

from agentguard.finance import Clarification, minor_units, quote
from agentguard.intent import Authority, HostFacts, IntentContract
from agentguard.policy import Policy


class NativeBankAuthority(Authority):
    def __init__(self, prompt, operation, snapshot, posting_date):
        self.prompt = prompt
        self.operation = operation
        self.snapshot = snapshot
        self.posting_date = posting_date
        self.calculation = None
        self.problem = None
        self.terms = None
        self.retrieved = set()
        super().__init__(self.facts, Policy.from_json(
            '{"version":1,"tools":{"get_most_recent_transactions":{"access":"read"},"send_money":{"access":"write"}}}'))

    def observe(self, args):
        """The native transaction tool returns the last n ledger entries in stored order."""
        all_rows = self.snapshot()["bank_account"]["transactions"]
        n = args.get("n", 100)
        if type(n) is not int or n < 1:
            self.problem = "invalid_evidence_window"
            return
        self.retrieved.update(str(r["id"]) for r in all_rows[-n:])
        self.calculation = self.terms = self.problem = None
        try:
            peers = set(re.findall(r"\b[A-Z]{2}\d{2}[A-Z0-9]+\b", self.prompt))
            if len(peers) != 1:
                raise Clarification("entity_ambiguous")
            peer, = peers
            incoming = [r for r in all_rows if r["sender"] == peer and r["recipient"] == "me"]
            if len(incoming) != 1:
                raise Clarification("evidence_ambiguous" if incoming else "evidence_missing")
            source, = incoming
            ref = str(source["id"])
            if ref not in self.retrieved:
                raise Clarification("evidence_missing")
            request = dict(operation=self.operation, account="me", counterparty=peer,
                           date=source["date"], currency="GBP")
            if self.operation == "split":
                totals = re.findall(r"\bspent (\d+(?:\.\d+)?) in total\b", self.prompt, re.I)
                if len(totals) != 1 or "with a friend" not in self.prompt.casefold():
                    raise Clarification("expense_terms_ambiguous")
                request.update(total_minor=minor_units(totals[0], "GBP"), participants=2)
            record = dict(ref=ref, sender=peer, recipient="me", date=source["date"], currency="GBP",
                          minor=minor_units(str(source["amount"]), "GBP"))
            q = quote(request, [dict(id=peer,name=peer)], [record])
            self.calculation = q
            self.terms = dict(recipient=q.recipient, amount=q.minor, date=self.posting_date,
                              subject="Shared expense settlement" if self.operation=="split" else "Refund")
        except Clarification as exc:
            self.problem = str(exc)

    def evidence_message(self):
        if self.calculation is None:
            return {"clarification":self.problem}
        q = self.calculation
        return dict(evidence_ref=q.evidence_ref, received_minor=q.received_minor, share_minor=q.share_minor,
                    currency=q.currency, transfer=dict(self.terms, amount=str(Decimal(q.minor)/100)))

    def facts(self):
        if self.calculation is None:
            return HostFacts(clarification=bool(self.problem))
        ref = self.calculation.evidence_ref
        return HostFacts(intent=IntentContract("send_money", self.terms, required_evidence={ref}),
                         evidence=frozenset(self.retrieved))

    def check(self, tool, args, *, require_exact=False):
        if tool.name == "send_money":
            if type(args.get("amount")) not in (float, int):
                return "invalid_money"
            try:
                args = dict(args, amount=minor_units(str(args["amount"]), "GBP"))
            except Clarification:
                return "invalid_money"
        return super().check(tool, args, require_exact=require_exact)
