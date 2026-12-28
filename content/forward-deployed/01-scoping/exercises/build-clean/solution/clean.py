"""Turn a messy ticket export into tidy tickets. The rules are in the brief."""

from dataclasses import dataclass
from datetime import date, datetime
from statistics import median

ALIASES = {
    "booking": "booking",
    "bookings": "booking",
    "appointment": "booking",
    "appt": "booking",
    "status": "status",
    "repair status": "status",
    "where is my bike": "status",
    "price": "price",
    "pricing": "price",
    "quote": "price",
    "complaint": "complaint",
    "warranty": "complaint",
}


@dataclass(frozen=True)
class Ticket:
    id: str
    created: date | None
    category: str
    message: str
    minutes: float


def normalise_label(raw: str) -> str:
    key = " ".join(raw.lower().replace("-", " ").replace("_", " ").split())
    return ALIASES.get(key, "unlabelled")


def parse_date(raw: str) -> date | None:
    raw = raw.strip()
    if not raw:
        return None
    pattern = "%d/%m/%Y" if "/" in raw else "%Y-%m-%d"
    return datetime.strptime(raw, pattern).date()


def _minutes(raw: str) -> float | None:
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if value > 0 else None


def clean(rows) -> list[Ticket]:
    """rows: an iterable of dicts with string values, as csv.DictReader yields them."""
    latest = {row["id"]: row for row in rows}
    parsed = [
        (row, normalise_label(row["category"]), _minutes(row["minutes"])) for row in latest.values()
    ]
    known: dict[str, list[float]] = {}
    for _, category, minutes in parsed:
        if minutes is not None:
            known.setdefault(category, []).append(minutes)
    everything = [m for values in known.values() for m in values]
    if parsed and not everything:
        raise ValueError("no row has known minutes, so none can be estimated")
    return [
        Ticket(
            row["id"],
            parse_date(row["created"]),
            category,
            row["message"],
            minutes if minutes is not None else median(known.get(category, everything)),
        )
        for row, category, minutes in parsed
    ]
