from graders import grade


def test_finds_the_expected_text():
    assert grade("it costs 250 rupees.", "250") is True


def test_capital_letters_do_not_matter():
    assert grade("Yes, bring it in.", "yes") is True, "'Yes' should match 'yes'"


def test_says_no_when_it_is_missing():
    assert grade("Sure, bring them in!", "250") is False
