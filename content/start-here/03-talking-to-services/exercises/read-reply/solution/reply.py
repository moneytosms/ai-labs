import json


def read_count(text):
    """The in_stock number from the reply text."""
    return json.loads(text)["in_stock"]
