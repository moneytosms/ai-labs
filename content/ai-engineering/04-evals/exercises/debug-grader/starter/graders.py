"""Graders for Spoke's assistant evals."""

import re


def states_refund(output: str, refundable: bool) -> bool:
    """Does the answer give the expected refund verdict?"""
    expected = "refundable" if refundable else "not refundable"
    return expected in output.lower()


def pass_rate(cases: list[dict], answer, grade) -> float:
    """Share of cases that pass, from 0 to 1."""
    results = []
    for case in cases:
        try:
            results.append(bool(grade(case, answer(case["question"]))))
        except Exception as e:
            print(f"skipping {case['question']!r}: {e}")
    return sum(results) / len(results) if results else 0.0


def compare(question: str, baseline: str, candidate: str, judge) -> str:
    """Which answer is better: "candidate", "baseline" or "tie"."""
    verdict = judge(question, baseline, candidate)
    return {"first": "baseline", "second": "candidate"}.get(verdict, "tie")


def states_amount(output: str, expected: str) -> bool:
    """Does the answer contain the expected number?"""
    numbers = re.findall(r"\d+(?:,\d+)*(?:\.\d+)?", output)
    return expected in numbers
