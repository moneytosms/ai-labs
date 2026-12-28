def should_retry(status: int) -> bool:
    """Could sending the same request again help, after a reply with this status?"""
    return status == 429 or status >= 500
