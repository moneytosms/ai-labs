"""Baseline numbers for Spoke's front desk. The rules are in the brief."""

import csv
import re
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
    result: dict[str, tuple[int, float]] = {}
    for t in tickets:
        count, minutes = result.get(t.category, (0, 0.0))
        result[t.category] = (count + 1, minutes + t.minutes)
    return result


def classify(message: str) -> str | None:
    matches = [
        category
        for category, words in KEYWORDS.items()
        if any(re.search(rf"\b{re.escape(w)}\b", message, re.IGNORECASE) for w in words)
    ]
    return matches[0] if len(matches) == 1 else None


def score(tickets: list[Ticket]) -> tuple[float, float]:
    guesses = [(classify(t.message), t.category) for t in tickets]
    covered = [(g, c) for g, c in guesses if g]
    scorable = [(g, c) for g, c in covered if c != "unlabelled"]
    coverage = len(covered) / len(tickets) if tickets else 0.0
    accuracy = sum(g == c for g, c in scorable) / len(scorable) if scorable else 0.0
    return coverage, accuracy


def best_target(tickets: list[Ticket]) -> str:
    candidates = {
        c: minutes
        for c, (_, minutes) in totals(tickets).items()
        if c not in ("unlabelled", "complaint")
    }
    return min(candidates, key=lambda c: (-candidates[c], c))
