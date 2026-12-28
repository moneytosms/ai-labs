from evals import find_regressions, score


def case(category, question, expect="ok"):
    return {"category": category, "question": question, "expect": expect}


def same(case, output):
    return output == case["expect"]


def counts(passed, total):
    return {"passed": passed, "total": total}


def test_scores_each_category_on_its_own():
    cases = [case("refunds", "a"), case("stock", "b"), case("refunds", "c")]
    replies = {"a": "ok", "b": "ok", "c": "wrong"}
    assert score(cases, replies.get, same) == {"refunds": counts(1, 2), "stock": counts(1, 1)}


def test_a_crashed_answer_is_a_failed_case():
    def answer(question):
        if question == "boom":
            raise TimeoutError("model timed out")
        return "ok"

    result = score([case("refunds", "boom"), case("refunds", "a")], answer, same)
    assert result == {"refunds": counts(1, 2)}, (
        "a timeout is a failure: keep the case in the total and carry on"
    )


def test_a_crashed_grader_is_a_failed_case():
    def grade(case, output):
        raise KeyError("expect")

    assert score([case("stock", "a")], lambda q: "ok", grade) == {"stock": counts(0, 1)}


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
