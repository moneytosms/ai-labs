from evals import score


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
