def chunk_words(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks of words."""
    words = text.split()
    step = size + overlap
    return [" ".join(words[i : i + size]) for i in range(0, len(words) - size + 1, step)]


def build_prompt(question: str, chunks: list[dict], scores: list[float], k: int = 3) -> str:
    """Put the k best chunks in front of the question, labelled with their ids."""
    ids = [c["id"] for c in chunks]
    texts = [c["text"] for c in chunks]
    ranked = [text for _, text in sorted(zip(scores, texts, strict=True), reverse=True)]
    sources = "\n".join(f"[{i}] {text}" for i, text in zip(ids, ranked[:k], strict=False))
    return (
        "Answer only from the sources. Cite the source id.\n"
        'If they do not contain the answer, say "Not in the manuals".\n\n'
        f"{sources}\n\nQuestion: {question}"
    )
