def next_word(counts, word, r):
    """The follower of `word` that r (0 up to 1) lands on, or None if there is none."""
    raise NotImplementedError


def write_sentence(counts, start, rand, max_words=12):
    """A sentence beginning with `start`. rand() gives a fresh r for each new word."""
    raise NotImplementedError
