from offer import offered

TOOLS = ["send_email", "lookup", "mark_paid"]


def test_a_clean_session_gets_every_tool_sorted():
    assert offered(TOOLS, {"send_email"}, False) == ["lookup", "mark_paid", "send_email"]


def test_a_tainted_session_loses_the_sending_tools():
    got = offered(TOOLS, {"send_email"}, True)
    assert got == ["lookup", "mark_paid"], "after reading outsider text, nothing may send data out"
