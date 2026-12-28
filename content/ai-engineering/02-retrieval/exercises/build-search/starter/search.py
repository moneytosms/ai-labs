import re


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def search(chunks: list[dict], query: str, k: int = 3) -> list[str]:
    raise NotImplementedError


def recall_at_k(chunks: list[dict], cases: list[dict], k: int) -> float:
    raise NotImplementedError
