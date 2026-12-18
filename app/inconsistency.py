import re
from decimal import Decimal, InvalidOperation


NUMBER = re.compile(r"(?<![\w.])(?:\$|₹|€|£)?\s*\d[\d,]*(?:\.\d+)?\s*(?:million|billion| млн|k|m|bn)?", re.I)
SCALE = {"k": Decimal(1000), "m": Decimal(1_000_000), "million": Decimal(1_000_000),
         "bn": Decimal(1_000_000_000), "billion": Decimal(1_000_000_000)}


def _canonical(value: str) -> tuple[Decimal, str] | None:
    match = NUMBER.search(value)
    if not match:
        return None
    token = match.group().strip().replace(",", "")
    currency = token[0] if token and token[0] in "$₹€£" else ""
    token = token.lstrip("$₹€£ ")
    suffix = re.search(r"(million|billion|bn|m|k)$", token, re.I)
    scale = SCALE.get(suffix.group(1).lower(), Decimal(1)) if suffix else Decimal(1)
    if suffix:
        token = token[:suffix.start()].strip()
    try:
        return Decimal(token) * scale, currency
    except InvalidOperation:
        return None


def find_candidates(metrics: list[dict]) -> list[dict]:
    """Find pairs with distinct numeric values; contextual resolution belongs to the LLM."""
    candidates = []
    for category in ("revenue", "users_customers", "funding_ask"):
        claims = [m for m in metrics if m.get("name") == category and m.get("value") != "not stated"
                  and m.get("slide_number") is not None and _canonical(str(m.get("value", "")))]
        for i, left in enumerate(claims):
            for right in claims[i + 1:]:
                a, b = _canonical(str(left["value"])), _canonical(str(right["value"]))
                if a and b and a != b:
                    candidates.append({"category": category, "claims": [left, right]})
    return candidates

