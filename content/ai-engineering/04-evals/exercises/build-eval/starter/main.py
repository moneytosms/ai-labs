"""Run your eval against a real model: lab run build-eval"""

import json
import os
import sys
from pathlib import Path

import httpx
from evals import find_regressions, score

# Edit this prompt, run again, and see which categories move.
PROMPT = (
    "You are Spoke's shop assistant. Unopened parts can be returned within 30 days. "
    "Opened brake pads cannot. A tube repair costs 250 rupees. Answer in one sentence, "
    "starting with yes or no when the question allows it."
)
CASES = [
    {"category": "refunds", "question": "Can I return opened brake pads?", "expect": "no"},
    {"category": "refunds", "question": "Unopened bell, 10 days old: return?", "expect": "yes"},
    {"category": "refunds", "question": "Unopened lock, 3 months old: return?", "expect": "no"},
    {"category": "prices", "question": "What does a tube repair cost?", "expect": "250"},
]


REPLIES: list[str] = []  # one entry per answer the endpoint sent back


def answer(question: str) -> str:
    key = os.environ.get("LAB_API_KEY", "")
    response = httpx.post(
        os.environ["LAB_BASE_URL"].rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {key}"} if key else {},
        json={
            "model": os.environ["LAB_MODEL"],
            "messages": [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": question},
            ],
        },
        timeout=60,
    )
    response.raise_for_status()
    text = response.json()["choices"][0]["message"]["content"]
    REPLIES.append(text)
    print(f"{question} -> {text}")
    return text


def answer_or_report(question: str) -> str:
    try:
        return answer(question)
    except Exception as error:
        print(f"FAILED {question} -> {error!r}")
        raise


def grade(case: dict, output: str) -> bool:
    words = output.lower().replace(",", " ").replace(".", " ").split()
    return case["expect"] in words


if __name__ == "__main__":
    results = score(CASES, answer_or_report, grade)
    print(json.dumps(results, indent=2))
    if not REPLIES:
        sys.exit("no answer from the model endpoint: check LAB_BASE_URL, LAB_MODEL and the server. No baseline saved.")
    saved = Path("baseline.json")
    if not saved.exists():
        saved.write_text(json.dumps(results))
        print("saved as the baseline")
    else:
        worse = find_regressions(json.loads(saved.read_text()), results)
        sys.exit(f"worse than baseline: {', '.join(worse)}" if worse else 0)
