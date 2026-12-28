"""Optional live run: label tickets with a real model and compare with the keyword rule."""

import csv
import os

import httpx

import baseline

PROMPT = "Label this bike shop message with one word: booking, status, price or complaint."


def ask(message: str) -> str:
    response = httpx.post(
        os.environ["LAB_BASE_URL"].rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {os.environ.get('LAB_API_KEY') or 'none'}"},
        json={
            "model": os.environ["LAB_MODEL"],
            "messages": [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": message},
            ],
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip().strip(".").lower()


def main() -> None:
    with open("tickets.csv", newline="") as f:
        tickets = baseline.clean(csv.DictReader(f))
    sample = [t for t in tickets if t.category != "unlabelled"][:20]
    model = sum(ask(t.message) == t.category for t in sample) / len(sample)
    coverage, accuracy = baseline.score(sample)
    print(f"keywords: answers {coverage:.0%}, right {accuracy:.0%} of those")
    print(f"model:    answers 100%, right {model:.0%}")


if __name__ == "__main__":
    main()
