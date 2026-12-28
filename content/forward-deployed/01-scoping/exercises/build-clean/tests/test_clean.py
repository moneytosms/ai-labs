import csv
from datetime import date
from pathlib import Path

import pytest

import clean


def row(id="T1", created="2026-03-09", category="status", message="hi", minutes="5"):
    return {
        "id": id,
        "created": created,
        "category": category,
        "message": message,
        "minutes": minutes,
    }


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
    assert clean.normalise_label(raw) == expected, f"label rule 2 for {raw!r}"


def test_dates():
    assert clean.parse_date("2026-03-09") == date(2026, 3, 9)
    assert clean.parse_date(" 09/03/2026 ") == date(2026, 3, 9), "the slash format is day first"
    assert clean.parse_date("") is None
    with pytest.raises(ValueError):
        clean.parse_date("March 9")


def test_later_duplicate_wins():
    got = clean.clean([row(minutes="5"), row(id="T2"), row(minutes="12")])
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
    got = {t.id: t.minutes for t in clean.clean(rows)}
    assert got["d"] == 5, f"minutes={missing!r} is missing: use the category median, not 0 or mean"


def test_category_with_no_known_minutes_uses_the_overall_median():
    rows = [
        row(id="a", minutes="4"),
        row(id="b", minutes="8"),
        row(id="c", category="price", minutes=""),
    ]
    assert {t.id: t.minutes for t in clean.clean(rows)}["c"] == 6


def test_no_known_minutes_at_all_is_an_error():
    with pytest.raises(ValueError):
        clean.clean([row(id="a", minutes=""), row(id="b", minutes="0")])
    assert clean.clean([]) == [], "no rows is not an error"


def test_duplicates_are_removed_before_taking_medians():
    rows = [
        row(id="a", minutes="2"),
        row(id="b", minutes="10"),
        row(id="b", minutes="10"),
        row(id="c", minutes=""),
    ]
    assert {t.id: t.minutes for t in clean.clean(rows)}["c"] == 6, "dedupe first, then fill"


def test_the_real_export():
    with (Path(__file__).parent / "tickets.csv").open(newline="") as f:
        tickets = clean.clean(csv.DictReader(f))
    assert len(tickets) == 59, "64 lines in the file, but some ids appear twice"
    assert sum(t.category == "status" for t in tickets) == 18
    assert sum(t.minutes for t in tickets) == 346.5
