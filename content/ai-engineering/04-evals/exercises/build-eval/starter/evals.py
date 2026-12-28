"""Score an assistant per category and compare with a baseline."""


def score(cases: list[dict], answer, grade) -> dict:
    """{category: {"passed": n, "total": n}}. See the brief."""
    raise NotImplementedError("score the cases")


def find_regressions(baseline: dict, current: dict) -> list[str]:
    """Sorted names of the categories that got worse. See the brief."""
    raise NotImplementedError("compare with the baseline")
