"""Graders for Spoke's assistant evals."""

import re

REFUSAL = re.compile(r"\b(?:not |non-|isn't )refundable\b")


def states_refund(output: str, refundable: bool) -> bool:
    """Does the answer give the expected refund verdict?"""
    text = output.lower()
    if REFUSAL.search(text):
        return not refundable
    return refundable and re.search(r"\brefundable\b", text) is not None


def pass_rate(cases: list[dict], answer, grade) -> float:
    """Share of cases that pass, from 0 to 1."""
    passed = 0
    for case in cases:
        try:
            passed += bool(grade(case, answer(case["question"])))
        except Exception as e:
            print(f"failed {case['question']!r}: {e}")
    return passed / len(cases) if cases else 0.0


def compare(question: str, baseline: str, candidate: str, judge) -> str:
    """Which answer is better: "candidate", "baseline" or "tie"."""
    forward = judge(question, baseline, candidate)
    backward = judge(question, candidate, baseline)
    if (forward, backward) == ("second", "first"):
        return "candidate"
    if (forward, backward) == ("first", "second"):
        return "baseline"
    return "tie"


def states_amount(output: str, expected: str) -> bool:
    """Does the answer contain the expected number?"""
    numbers = re.findall(r"\d+(?:,\d+)*(?:\.\d+)?", output)
    return expected.replace(",", "") in [n.replace(",", "") for n in numbers]
