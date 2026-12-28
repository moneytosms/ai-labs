"""Your first grader."""


def grade(output: str, expected: str) -> bool:
    """Is the expected text somewhere in the answer, ignoring capital letters?"""
    return expected.lower() in output.lower()
