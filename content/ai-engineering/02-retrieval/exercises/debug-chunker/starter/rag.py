def chunk_words(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks of words."""
    words = text.split()
    step = size + overlap
    return [" ".join(words[i : i + size]) for i in range(0, len(words) - size + 1, step)]
