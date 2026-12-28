def tidy_label(raw: str) -> str:
    """Remove the spaces around a label and make it lowercase."""
    return raw.strip().lower()
