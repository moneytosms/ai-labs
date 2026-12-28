"""Turn a messy ticket export into tidy tickets. The rules are in the brief.

1. Duplicates: the last line with an id wins.
2. Labels: tidy spaces and case, map through ALIASES, else "unlabelled".
3. Dates: two formats; blank is None; anything else raises ValueError.
4. Minutes: blank, not a number, or zero or less is missing; fill it with the category median.
"""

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
    """Rule 2 in the brief."""
    raise NotImplementedError


def parse_date(raw: str) -> date | None:
    """Rule 3 in the brief."""
    raise NotImplementedError


def clean(rows) -> list[Ticket]:
    """rows: a list of dicts of strings, one per line of the file. Rules 1 and 4."""
    raise NotImplementedError
