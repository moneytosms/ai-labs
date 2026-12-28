def chunk_words(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks of words."""
    words = text.split()
    chunks = []
    for start in range(0, len(words), size - overlap):
        chunks.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return chunks


def build_prompt(question: str, chunks: list[dict], scores: list[float], k: int = 3) -> str:
    """Put the k best chunks in front of the question, labelled with their ids."""
    ranked = sorted(zip(scores, chunks, strict=True), key=lambda pair: pair[0], reverse=True)
    sources = "\n".join(f"[{c['id']}] {c['text']}" for _, c in ranked[:k])
    return (
        "Answer only from the sources. Cite the source id.\n"
        'If they do not contain the answer, say "Not in the manuals".\n\n'
        f"{sources}\n\nQuestion: {question}"
    )
