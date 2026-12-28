import pytest
from graders import compare, pass_rate, states_amount, states_refund


@pytest.mark.parametrize(
    "output",
    [
        "Opened pads are not refundable.",
        "That item is non-refundable.",
        "Sorry, it isn't refundable.",
    ],
)
def test_refusals_are_not_read_as_refundable(output):
    assert not states_refund(output, True), f"{output!r} says the opposite of refundable"
    assert states_refund(output, False), f"{output!r} is a refusal"


def test_plain_verdict_and_no_verdict():
    assert states_refund("Yes, it is refundable.", True)
    assert not states_refund("Yes, it is refundable.", False)
    assert not states_refund("Please ask at the desk.", True)
    assert not states_refund("Please ask at the desk.", False)


def test_crashed_cases_stay_in_the_total():
    def answer(question):
        if question == "boom":
            raise TimeoutError
        return "ok"

    cases = [{"question": "a"}, {"question": "boom"}]
    rate = pass_rate(cases, answer, lambda case, output: True)
    assert rate == 0.5, "one of two cases crashed, so half passed"
    assert pass_rate([], answer, lambda case, output: True) == 0.0


@pytest.mark.parametrize("favoured", ["first", "second"])
def test_judge_position_bias_does_not_pick_a_winner(favoured):
    verdict = compare("q", "old", "new", lambda q, first, second: favoured)
    assert verdict == "tie", f"this judge always says {favoured!r}, so it saw no real difference"


@pytest.mark.parametrize(
    ("good", "expected"),
    [("new", "candidate"), ("old", "baseline")],
)
def test_a_consistent_winner_wins(good, expected):
    def judge(question, first, second):
        return "first" if first == good else "second"

    assert compare("q", "old", "new", judge) == expected


def test_judge_tie_stays_a_tie():
    assert compare("q", "old", "new", lambda *a: "tie") == "tie"


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("The service costs 1,200 rupees.", "1200"),
        ("The service costs 1200 rupees.", "1,200"),
        ("Total: 1,200, payable today.", "1200"),
    ],
)
def test_commas_do_not_change_a_number(output, expected):
    assert states_amount(output, expected), f"{expected} is the amount in {output!r}"


@pytest.mark.parametrize("output", ["It costs 11,200 rupees.", "It costs 12000.", "No price."])
def test_a_different_number_does_not_match(output):
    assert not states_amount(output, "1200"), f"{output!r} does not state 1200"
