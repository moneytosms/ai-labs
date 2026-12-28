from evals import find_regressions


def counts(passed, total):
    return {"passed": passed, "total": total}


def test_improved_average_does_not_hide_a_regression():
    baseline = {"refunds": counts(9, 10), "stock": counts(14, 20)}
    current = {"refunds": counts(6, 10), "stock": counts(20, 20)}
    assert find_regressions(baseline, current) == ["refunds"], (
        "the total rose from 23 to 26, but refunds fell: compare category by category"
    )


def test_compares_rates_not_counts():
    baseline = {"a": counts(4, 5), "b": counts(9, 10)}
    current = {"a": counts(7, 10), "b": counts(5, 5)}
    assert find_regressions(baseline, current) == ["a"], (
        "the number of cases changed, so compare passed / total"
    )


def test_equal_rates_are_not_a_regression():
    assert find_regressions({"a": counts(1, 2)}, {"a": counts(5, 10)}) == []


def test_missing_category_is_worse_and_new_one_is_not():
    baseline = {"stock": counts(1, 1), "refunds": counts(1, 1)}
    assert find_regressions(baseline, {"booking": counts(0, 1)}) == ["refunds", "stock"], (
        "a category that stopped being tested must not pass silently; report names sorted"
    )
