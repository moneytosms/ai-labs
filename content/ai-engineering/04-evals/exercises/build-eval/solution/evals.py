"""Score an assistant per category and compare with a baseline."""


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


def find_regressions(baseline: dict, current: dict) -> list[str]:
    """Sorted names of the categories that got worse. See the brief."""
    return sorted(
        name
        for name, before in baseline.items()
        if name not in current or _rate(current[name]) < _rate(before)
    )


def _rate(counts: dict) -> float:
    return counts["passed"] / counts["total"]
