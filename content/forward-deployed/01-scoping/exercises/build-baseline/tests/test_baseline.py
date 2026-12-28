import csv
from datetime import date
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


def row(id="T1", created="2026-03-09", category="status", message="hi", minutes="5"):
    return {
        "id": id,
        "created": created,
        "category": category,
        "message": message,
        "minutes": minutes,
    }


def ticket(category="status", message="hi", minutes=5.0, id="T1"):
    return Ticket(id, date(2026, 3, 9), category, message, minutes)


@pytest.mark.parametrize(
    "raw, expected",
    [
        (" Booking ", "booking"),
        ("APPT", "booking"),
        ("repair-status", "status"),
        ("where is  my bike", "status"),
        ("Repair_Status", "status"),
        ("misc", "unlabelled"),
        ("", "unlabelled"),
    ],
)
def test_labels(raw, expected):
    assert baseline.normalise_label(raw) == expected, f"label rule 2 for {raw!r}"


def test_dates():
    assert baseline.parse_date("2026-03-09") == date(2026, 3, 9)
    assert baseline.parse_date(" 09/03/2026 ") == date(2026, 3, 9), "the slash format is day first"
    assert baseline.parse_date("") is None
    with pytest.raises(ValueError):
        baseline.parse_date("March 9")


def test_later_duplicate_wins():
    got = baseline.clean([row(minutes="5"), row(id="T2"), row(minutes="12")])
    assert sorted(t.id for t in got) == ["T1", "T2"], "one ticket per id"
    assert {t.id: t.minutes for t in got}["T1"] == 12, "the last row for an id is the correction"


@pytest.mark.parametrize("missing", ["", "n/a", "0", "-3"])
def test_missing_minutes_are_filled_from_the_category(missing):
    rows = [
        row(id="a", minutes="4"),
        row(id="b", minutes="5"),
        row(id="c", minutes="30"),
        row(id="d", minutes=missing),
        row(id="e", category="price", minutes="100"),
    ]
    got = {t.id: t.minutes for t in baseline.clean(rows)}
    assert got["d"] == 5, f"minutes={missing!r} is missing: use the category median, not 0 or mean"


def test_category_with_no_known_minutes_uses_the_overall_median():
    rows = [
        row(id="a", minutes="4"),
        row(id="b", minutes="8"),
        row(id="c", category="price", minutes=""),
    ]
    assert {t.id: t.minutes for t in baseline.clean(rows)}["c"] == 6


def test_no_known_minutes_at_all_is_an_error():
    with pytest.raises(ValueError):
        baseline.clean([row(id="a", minutes=""), row(id="b", minutes="0")])
    assert baseline.clean([]) == [], "no rows is not an error"


def test_duplicates_are_removed_before_taking_medians():
    rows = [
        row(id="a", minutes="2"),
        row(id="b", minutes="10"),
        row(id="b", minutes="10"),
        row(id="c", minutes=""),
    ]
    assert {t.id: t.minutes for t in baseline.clean(rows)}["c"] == 6, "dedupe first, then fill"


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


def test_the_real_export():
    with (Path(__file__).parent / "tickets.csv").open(newline="") as f:
        tickets = baseline.clean(csv.DictReader(f))
    assert len(tickets) == 59
    got = baseline.totals(tickets)
    assert {c: n for c, (n, _) in got.items()} == EXPECTED_COUNTS
    assert {c: m for c, (_, m) in got.items()} == EXPECTED_MINUTES
    coverage, accuracy = baseline.score(tickets)
    assert coverage == pytest.approx(EXPECTED_COVERAGE)
    assert accuracy == pytest.approx(EXPECTED_ACCURACY)
    assert baseline.best_target(tickets) == "status"
