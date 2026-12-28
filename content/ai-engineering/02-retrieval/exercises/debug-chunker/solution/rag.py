def chunk_words(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks of words."""
    words = text.split()
    chunks = []
    for start in range(0, len(words), size - overlap):
        chunks.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return chunks
