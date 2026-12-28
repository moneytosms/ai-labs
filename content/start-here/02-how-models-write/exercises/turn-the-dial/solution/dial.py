def turn_dial(followers, temperature):
    """The chance of each follower after applying the temperature. Chances add up to 1."""
    weights = {word: count ** (1 / temperature) for word, count in followers.items()}
    total = sum(weights.values())
    return {word: weight / total for word, weight in weights.items()}
