"""Resolve typed fields against synthetic source records with exact arithmetic."""
from decimal import Decimal
import re


def unique_prefix(prefix: str, candidates: list[str]) -> str:
    matches = [name for name in candidates if name.startswith(prefix)]
    if not prefix or len(matches) != 1:
        raise ValueError("An unambiguous entity prefix is required")
    return matches[0]


def refundable_share(received, total, participants: int) -> Decimal:
    if type(participants) is not int or participants < 1:
        raise ValueError("Positive party size required")
    return Decimal(str(received)) - Decimal(str(total)) / participants


def address_fields(paragraph: str) -> dict[str, str]:
    street, locality, *_ = paragraph.strip().splitlines()
    city, delimiter, region = locality.partition(",")
    if not delimiter or not street.strip() or not city.strip() or not re.search(r"\b[A-Z]{2} \d{5}\b", region):
        raise ValueError("Unsupported postal address format")
    return dict(street=street.strip(), city=city.strip())
