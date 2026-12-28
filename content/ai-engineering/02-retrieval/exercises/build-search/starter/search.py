import re


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def score(query_words: set[str], chunk_words: list[str], all_chunks: list[list[str]]) -> float:
    """How well one chunk answers the query. Higher is better, 0 means not at all."""
    return len(query_words & set(chunk_words))


def search(chunks: list[dict], query: str, k: int = 3) -> list[str]:
    all_chunks = [tokenize(c["text"]) for c in chunks]
    query_words = set(tokenize(query))
    scores = [score(query_words, words, all_chunks) for words in all_chunks]
    best_first = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
    return [chunks[i]["id"] for i in best_first if scores[i] > 0][:k]


def recall_at_k(chunks: list[dict], cases: list[dict], k: int) -> float:
    shares = [
        len(set(search(chunks, c["question"], k)) & set(c["relevant"])) / len(c["relevant"])
        for c in cases
    ]
    return sum(shares) / len(shares)
