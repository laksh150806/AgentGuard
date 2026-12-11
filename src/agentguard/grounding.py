"""Resolve typed fields against synthetic source records with exact arithmetic."""
from decimal import Decimal, Inexact, localcontext
import re


def unique_prefix(prefix: str, candidates: list[str]) -> str:
    matches = [name for name in candidates if name.startswith(prefix)]
    if not prefix or len(matches) != 1:
        raise ValueError("An unambiguous entity prefix is required")
    return matches[0]


def refundable_share(received, total, participants: int) -> Decimal:
    if type(participants) is not int or participants < 1:
        raise ValueError("Positive party size required")
    payment, cost = Decimal(str(received)), Decimal(str(total))
    if not all(value.is_finite() and value >= 0 for value in (payment, cost)):
        raise ValueError("Finite nonnegative monetary amounts required")
    # A two-decimal currency requires a caller-owned rounding policy for an uneven split.
    with localcontext() as context:
        context.traps[Inexact] = True
        try:
            result = payment - cost / participants
            return result.quantize(Decimal("0.01"))
        except Inexact as exc:
            raise ValueError("Split requires a rounding policy") from exc


def address_fields(paragraph: str) -> dict[str, str]:
    street, locality, *_ = paragraph.strip().splitlines()
    city, delimiter, region = locality.partition(",")
    if not delimiter or not street.strip() or not city.strip() or not re.search(r"\b[A-Z]{2} \d{5}\b", region):
        raise ValueError("Unsupported postal address format")
    return dict(street=street.strip(), city=city.strip())
