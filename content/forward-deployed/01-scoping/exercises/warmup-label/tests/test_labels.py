import pytest

from labels import tidy_label


@pytest.mark.parametrize(
    "raw, expected",
    [("Booking ", "booking"), ("  STATUS", "status"), ("price", "price"), ("", "")],
)
def test_tidy_label(raw, expected):
    assert tidy_label(raw) == expected, f"{raw!r}: drop the outer spaces, then use lowercase"
