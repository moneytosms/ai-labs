from messages import build_messages

EARLIER = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]
NEW = {"role": "user", "content": "Which pads?"}


def test_the_first_question_is_a_list_of_one():
    assert build_messages([], "Which pads?") == [NEW]


def test_the_question_goes_after_everything_said_before():
    got = build_messages(list(EARLIER), "Which pads?")
    assert got == [*EARLIER, NEW], f"expected the old messages, then the new one. Got {got}"


def test_history_is_left_alone():
    history = list(EARLIER)
    build_messages(history, "Which pads?")
    assert history == EARLIER, "history changed. Make a new list instead of adding to the old one."
