def recall_at_k(cases: list[dict], k: int) -> float:
    shares = [len(set(c["found"][:k]) & set(c["relevant"])) / len(c["relevant"]) for c in cases]
    return sum(shares) / len(shares)
