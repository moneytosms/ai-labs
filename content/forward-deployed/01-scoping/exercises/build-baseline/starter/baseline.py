"""Baseline numbers for Spoke's front desk. The rules are in the brief."""

from dataclasses import dataclass
from datetime import date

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

KEYWORDS = {
    "booking": ["book", "appointment", "slot"],
    "status": ["ready", "status", "pick up"],
    "price": ["price", "cost", "how much", "quote"],
    "complaint": ["refund", "broken again", "unhappy"],
}


@dataclass(frozen=True)
class Ticket:
    id: str
    created: date | None
    category: str
    message: str
    minutes: float


def normalise_label(raw: str) -> str:
    raise NotImplementedError


def parse_date(raw: str) -> date | None:
    raise NotImplementedError


def clean(rows) -> list[Ticket]:
    """rows: an iterable of dicts with string values, as csv.DictReader yields them."""
    raise NotImplementedError


def totals(tickets: list[Ticket]) -> dict[str, tuple[int, float]]:
    raise NotImplementedError


def classify(message: str) -> str | None:
    raise NotImplementedError


def score(tickets: list[Ticket]) -> tuple[float, float]:
    raise NotImplementedError


def best_target(tickets: list[Ticket]) -> str:
    raise NotImplementedError
