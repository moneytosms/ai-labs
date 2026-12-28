from pairs import count_pairs


def test_one_short_note():
    assert count_pairs(["check the brake"]) == {"check": {"the": 1}, "the": {"brake": 1}}, (
        "Three words make two pairs. The last word has nothing after it, so it gets no entry."
    )


def test_counts_add_up_across_notes():
    got = count_pairs(["check the brake", "check the chain"])
    assert got == {"check": {"the": 2}, "the": {"brake": 1, "chain": 1}}, (
        "A pair seen again adds 1 to its count. Do not start over for each note."
    )


def test_notes_do_not_join_up():
    got = count_pairs(["oil chain", "pump tire"])
    assert got == {"oil": {"chain": 1}, "pump": {"tire": 1}}, (
        "'chain' ends one note and 'pump' starts another. They are not neighbors."
    )


def test_a_word_can_follow_itself():
    assert count_pairs(["very very worn"]) == {"very": {"very": 1, "worn": 1}}
