"""Baseline numbers for Spoke's front desk. The rules are in the brief."""

import csv
from dataclasses import dataclass

KEYWORDS = {
    "booking": ["book", "appointment", "slot"],
    "status": ["ready", "status", "pick up"],
    "price": ["price", "cost", "how much", "quote"],
    "complaint": ["refund", "broken again", "unhappy"],
}


@dataclass(frozen=True)
class Ticket:
    id: str
    category: str
    message: str
    minutes: float


def load(path: str = "tickets_clean.csv") -> list[Ticket]:
    """Already written: reads the cleaned tickets."""
    with open(path, newline="") as f:
        return [
            Ticket(r["id"], r["category"], r["message"], float(r["minutes"]))
            for r in csv.DictReader(f)
        ]


def totals(tickets: list[Ticket]) -> dict[str, tuple[int, float]]:
    raise NotImplementedError


def classify(message: str) -> str | None:
    raise NotImplementedError


def score(tickets: list[Ticket]) -> tuple[float, float]:
    raise NotImplementedError


def best_target(tickets: list[Ticket]) -> str:
    raise NotImplementedError
