import re


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def shared_words(question: str, text: str) -> int:
    return len(set(tokenize(question)) & set(tokenize(text)))
