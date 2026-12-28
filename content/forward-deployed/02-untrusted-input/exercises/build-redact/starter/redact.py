"""Blank out secrets before anything is written to a log."""


def redact(value, secrets: list[str]):
    """Return a copy of value with every secret replaced by "[redacted]"."""
    raise NotImplementedError
