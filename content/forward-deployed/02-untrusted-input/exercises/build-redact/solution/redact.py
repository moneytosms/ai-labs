"""Blank out secrets before anything is written to a log."""


def redact(value, secrets: list[str]):
    """Return a copy of value with every secret replaced by "[redacted]"."""
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, "[redacted]")
        return value
    if isinstance(value, dict):
        return {key: redact(item, secrets) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item, secrets) for item in value]
    return value
