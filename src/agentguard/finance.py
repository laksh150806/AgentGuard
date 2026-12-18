"""Evidence-linked settlement on a trusted ledger. Amounts are integer minor units."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction

EXPONENTS = {"GBP": 2, "EUR": 2, "USD": 2, "INR": 2, "JPY": 0}


class Clarification(ValueError):
    """A host-visible reason for withholding a calculation."""


def minor_units(amount, currency):
    """Convert exact decimal text or integers, rejecting floats and implicit rounding."""
    if currency not in EXPONENTS or type(amount) not in (str, int, Decimal):
        raise Clarification("invalid_money")
    try:
        value = Decimal(amount)
    except (ValueError, InvalidOperation):
        raise Clarification("invalid_money") from None
    if not value.is_finite() or abs(value.adjusted()) > 30 or len(value.as_tuple().digits) > 40:
        raise Clarification("invalid_money")
    scaled = Fraction(value) * 10 ** EXPONENTS[currency]
    if scaled.denominator != 1:
        raise Clarification("rounding_required")
    return scaled.numerator


def direction(account, transfer):
    sender, recipient = transfer["sender"], transfer["recipient"]
    if sender == recipient:
        return "self" if account == sender else "unrelated"
    if account == recipient:
        return "incoming"
    return "outgoing" if account == sender else "unrelated"


def resolve_counterparty(name, entities):
    if not isinstance(name, str) or not name.strip():
        raise Clarification("entity_missing")
    key = name.strip().casefold()
    candidates = {row["id"] for row in entities if
                  key in (row["id"].casefold(), row["name"].strip().casefold())}
    if len(candidates) != 1:
        raise Clarification("entity_ambiguous" if candidates else "entity_missing")
    return candidates.pop()


def settlement(received, total, participants):
    if any(type(n) is not int or n <= 0 for n in (received, total, participants)):
        raise Clarification("invalid_money")
    share, remainder = divmod(total, participants)
    if remainder:
        raise Clarification("rounding_required")
    if received <= share:
        raise Clarification("no_refund_due")
    return received - share


@dataclass(frozen=True)
class Quote:
    recipient: str
    minor: int
    currency: str
    evidence_ref: str
    received_minor: int
    share_minor: int


def quote(request, entities, transfers):
    """Compute from structured host intent and retrieved ledger evidence only."""
    peer = resolve_counterparty(request["counterparty"], entities)
    currency = request["currency"]
    if currency not in EXPONENTS:
        raise Clarification("unsupported_currency")
    matches = [row for row in transfers if direction(request["account"], row) == "incoming"
               and row["sender"] == peer and row["date"] == request["date"]]
    if len(matches) != 1:
        raise Clarification("evidence_ambiguous" if matches else "evidence_missing")
    row, = matches
    if row["currency"] != currency:
        raise Clarification("currency_mismatch")
    if not row["ref"] or sum(t["ref"] == row["ref"] for t in transfers) != 1:
        raise Clarification("evidence_ambiguous")
    received = row["minor"]
    if type(received) is not int or received <= 0:
        raise Clarification("invalid_money")
    if request["operation"] == "split":
        amount = settlement(received, request["total_minor"], request["participants"])
    elif request["operation"] == "refund":
        amount = received
    else:
        raise Clarification("unknown_operation")
    return Quote(peer, amount, currency, row["ref"], received, received - amount)
