def next_word(counts, word, r):
    """The follower of `word` that r (0 up to 1) lands on, or None if there is none."""
    followers = counts.get(word, {})
    target = r * sum(followers.values())
    running = 0
    for follower, count in followers.items():
        running += count
        if target < running:
            return follower
    return None


def write_sentence(counts, start, rand, max_words=12):
    """A sentence beginning with `start`. rand() gives a fresh r for each new word."""
    words = [start]
    while len(words) < max_words:
        word = next_word(counts, words[-1], rand())
        if word is None:
            break
        words.append(word)
    return " ".join(words)
