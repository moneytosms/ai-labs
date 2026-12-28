from shared import shared_words


def test_counts_words_found_in_both():
    assert shared_words("stem torque", "Stem bolts torque 5 Nm") == 2


def test_nothing_in_common_is_zero():
    assert shared_words("warranty refund", "Stem bolts torque 5 Nm") == 0


def test_a_repeated_word_counts_once():
    got = shared_words("brake brake pads", "Brake pads. Brake cable.")
    assert got == 2, f"'brake' and 'pads' are two different words, you returned {got}"
