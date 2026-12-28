import math
import re
from collections import Counter

K1, B = 1.2, 0.75


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def search(chunks: list[dict], query: str, k: int = 3) -> list[str]:
    counts = [Counter(tokenize(c["text"])) for c in chunks]
    average = sum(c.total() for c in counts) / len(counts) if counts else 0
    scores = [0.0] * len(chunks)
    for term in set(tokenize(query)):
        df = sum(term in c for c in counts)
        idf = math.log(1 + (len(chunks) - df + 0.5) / (df + 0.5))
        for i, count in enumerate(counts):
            if tf := count[term]:
                norm = K1 * (1 - B + B * count.total() / average)
                scores[i] += idf * tf * (K1 + 1) / (tf + norm)
    ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
    return [chunks[i]["id"] for i in ranked if scores[i] > 0][:k]


def recall_at_k(chunks: list[dict], cases: list[dict], k: int) -> float:
    shares = [
        len(set(search(chunks, c["question"], k)) & set(c["relevant"])) / len(c["relevant"])
        for c in cases
    ]
    return sum(shares) / len(shares)
