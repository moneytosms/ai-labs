import pytest
from dial import turn_dial

ROW = {"pads": 3, "cable": 1}


def test_temperature_one_keeps_the_counted_shares():
    assert turn_dial(ROW, 1) == pytest.approx({"pads": 0.75, "cable": 0.25}), (
        "At 1 the chances are each count divided by the total."
    )


def test_low_temperature_sharpens():
    assert turn_dial(ROW, 0.5) == pytest.approx({"pads": 0.9, "cable": 0.1}), (
        "At 0.5 the weights are 3**2 = 9 and 1**2 = 1."
    )


def test_high_temperature_flattens():
    got = turn_dial({"pads": 9, "cable": 1}, 2)
    assert got == pytest.approx({"pads": 0.75, "cable": 0.25}), (
        "At 2 the weights are square roots: 3 and 1."
    )


def test_very_low_temperature_is_nearly_certain():
    assert turn_dial(ROW, 0.1)["pads"] > 0.999, "A tiny temperature almost always takes the top word."


def test_chances_add_to_one():
    got = turn_dial({"pads": 5, "cable": 2, "lever": 1}, 1.7)
    assert sum(got.values()) == pytest.approx(1), "Divide every weight by the total weight."
