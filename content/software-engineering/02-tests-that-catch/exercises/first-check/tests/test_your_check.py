import late_checks


def correct(days):
    return days > 7


def off_by_one(days):
    return days >= 7


def test_your_check_accepts_the_correct_code():
    late_checks.check_late_rule(correct)


def test_your_check_catches_the_bug():
    try:
        late_checks.check_late_rule(off_by_one)
    except AssertionError:
        return
    raise AssertionError(
        "The broken code still passed. A customer who pays on the last allowed day is "
        "charged a late fee. Which number of days is that?"
    )
