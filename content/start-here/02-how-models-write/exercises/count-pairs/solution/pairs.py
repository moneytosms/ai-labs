def count_pairs(notes):
    """Count which word follows which: {word: {next_word: times}}."""
    counts = {}
    for note in notes:
        words = note.split()
        for first, second in zip(words, words[1:]):
            followers = counts.setdefault(first, {})
            followers[second] = followers.get(second, 0) + 1
    return counts
