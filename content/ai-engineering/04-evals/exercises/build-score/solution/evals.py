"""Score an assistant per category."""


def score(cases: list[dict], answer, grade) -> dict:
    """{category: {"passed": n, "total": n}}. See the brief."""
    results = {}
    for case in cases:
        counts = results.setdefault(case["category"], {"passed": 0, "total": 0})
        counts["total"] += 1
        try:
            counts["passed"] += bool(grade(case, answer(case["question"])))
        except Exception:
            pass
    return results
