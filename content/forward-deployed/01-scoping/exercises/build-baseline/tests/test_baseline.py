from pathlib import Path

import pytest

import baseline
from baseline import Ticket

EXPECTED_COUNTS = {"booking": 25, "status": 18, "unlabelled": 4, "complaint": 3, "price": 9}
EXPECTED_MINUTES = {
    "booking": 81.0,
    "status": 136.0,
    "unlabelled": 30.0,
    "complaint": 64.5,
    "price": 35.0,
}
EXPECTED_COVERAGE = 47 / 59
EXPECTED_ACCURACY = 40 / 44


def ticket(category="status", message="hi", minutes=5.0, id="T1"):
    return Ticket(id, category, message, minutes)


def test_totals():
    got = baseline.totals([ticket(minutes=4), ticket(minutes=6), ticket("price", minutes=2)])
    assert got == {"status": (2, 10), "price": (1, 2)}


@pytest.mark.parametrize(
    "message, expected",
    [
        ("Can I BOOK a service?", "booking"),
        ("How much is a tube?", "price"),
        ("I saw you on Facebook", None),
        ("Is it already done?", None),
        ("Is it ready and how much is it?", None),
        ("Is it ready? What is the status?", "status"),
        ("Hello", None),
    ],
)
def test_classify(message, expected):
    assert baseline.classify(message) == expected, (
        f"{message!r}: whole words only, and exactly one category must match"
    )


def test_score():
    tickets = [
        ticket("status", "is it ready"),
        ticket("booking", "how much"),
        ticket("unlabelled", "refund"),
        ticket("price", "hello"),
    ]
    coverage, accuracy = baseline.score(tickets)
    assert coverage == 0.75, "coverage counts every ticket that got a category"
    assert accuracy == 0.5, "accuracy skips unlabelled tickets and tickets with no category"
    assert baseline.score([]) == (0.0, 0.0)


def test_best_target_ranks_by_minutes_not_count():
    tickets = [ticket("booking", minutes=1) for _ in range(5)] + [ticket("status", minutes=9)]
    assert baseline.best_target(tickets) == "status"


def test_best_target_skips_complaints_and_unlabelled():
    tickets = [
        ticket("complaint", minutes=90),
        ticket("unlabelled", minutes=80),
        ticket("status", minutes=3),
        ticket("price", minutes=3),
    ]
    assert baseline.best_target(tickets) == "price", "ties go to the alphabetically first"


def test_the_real_tickets():
    tickets = baseline.load(Path(__file__).parent / "tickets_clean.csv")
    got = baseline.totals(tickets)
    assert {c: n for c, (n, _) in got.items()} == EXPECTED_COUNTS
    assert {c: m for c, (_, m) in got.items()} == EXPECTED_MINUTES
    coverage, accuracy = baseline.score(tickets)
    assert coverage == pytest.approx(EXPECTED_COVERAGE)
    assert accuracy == pytest.approx(EXPECTED_ACCURACY)
    assert baseline.best_target(tickets) == "status"
