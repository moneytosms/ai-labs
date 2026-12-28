import re


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def shared_words(question: str, text: str) -> int:
    raise NotImplementedError
