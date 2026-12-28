import pytest
from write import next_word, write_sentence

COUNTS = {
    "check": {"the": 1},
    "the": {"brake": 1},
    "brake": {"pads": 3, "cable": 1},
}


@pytest.mark.parametrize(
    ("r", "word"),
    [(0.0, "pads"), (0.5, "pads"), (0.74, "pads"), (0.75, "cable"), (0.99, "cable")],
)
def test_each_word_owns_its_share(r, word):
    assert next_word(COUNTS, "brake", r) == word, (
        f"'pads' owns 0 up to 0.75 and 'cable' the rest. r = {r} should give '{word}'."
    )


def test_three_followers():
    counts = {"new": {"chain": 1, "tube": 2, "bell": 1}}
    got = [next_word(counts, "new", r) for r in (0.1, 0.3, 0.7, 0.8)]
    assert got == ["chain", "tube", "tube", "bell"], "Shares are 1/4, then 2/4, then 1/4."


def test_unknown_word_has_no_next():
    assert next_word(COUNTS, "pads", 0.5) is None, "Nothing followed 'pads', so return None."


def test_writes_until_nothing_follows():
    got = write_sentence(COUNTS, "check", lambda: 0.0)
    assert got == "check the brake pads", "Keep adding words until there is no next one."


def test_asks_for_a_new_number_each_word():
    numbers = iter([0.0, 0.0, 0.9, 0.0])
    got = write_sentence(COUNTS, "check", lambda: next(numbers))
    assert got == "check the brake cable", "Call rand() again for every new word."


def test_stops_at_max_words():
    loop = {"round": {"round": 1}}
    got = write_sentence(loop, "round", lambda: 0.0, max_words=4)
    assert got == "round round round round", "max_words counts the starting word too."
