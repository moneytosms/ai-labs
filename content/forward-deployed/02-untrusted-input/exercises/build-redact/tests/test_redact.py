from redact import redact

KEY = "sk-test-123"


def test_a_string():
    assert redact(f"Bearer {KEY} and {KEY}", [KEY]) == "Bearer [redacted] and [redacted]"


def test_inside_dicts_and_lists_at_any_depth():
    got = redact({"headers": [{"auth": KEY}], "n": 3}, [KEY])
    assert got == {"headers": [{"auth": "[redacted]"}], "n": 3}, "secrets hide deep inside"


def test_the_original_is_not_changed():
    data = {"headers": [KEY]}
    redact(data, [KEY])
    assert data == {"headers": [KEY]}, "return a copy: the tool still needs the real value"


def test_several_secrets_and_an_empty_one():
    assert redact("a-one b-two", ["one", "", "two"]) == "a-[redacted] b-[redacted]", (
        "skip empty strings: replacing '' would put [redacted] between every letter"
    )
