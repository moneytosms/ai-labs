import pytest

from guard import Denied, Guard, Tool

KEY = "sk-test-123"


def is_str(value):
    return isinstance(value, str)


def make(answer=True, **extra):
    ran, asked = [], []

    def tool(name, **flags):
        def run(**args):
            ran.append((name, args))
            return f"ran {name}"

        return Tool(run=run, params={"text": is_str}, **flags)

    tools = {
        "read": tool("read", returns_untrusted=True),
        "lookup": tool("lookup"),
        "send": tool("send", outbound=True),
        "pay": tool("pay", irreversible=True),
        **extra,
    }

    def approve(name, args):
        asked.append(name)
        return answer

    roles = {"clerk": set(tools), "viewer": {"lookup"}}
    return Guard(tools, roles, approve, secrets=[KEY, ""]), ran, asked


def test_allowed_call_runs_and_is_logged():
    guard, ran, _ = make()
    assert guard.call("clerk", "lookup", {"text": "x"}) == "ran lookup"
    assert ran == [("lookup", {"text": "x"})]
    assert guard.log == [
        {
            "role": "clerk",
            "tool": "lookup",
            "args": {"text": "x"},
            "outcome": "allowed",
            "reason": "",
        }
    ]


@pytest.mark.parametrize("role, name", [("viewer", "send"), ("nobody", "lookup"), ("clerk", "rm")])
def test_role_allow_list(role, name):
    guard, ran, _ = make()
    with pytest.raises(Denied):
        guard.call(role, name, {"text": "x"})
    assert ran == [], "a refused tool must not run"
    assert guard.log[-1]["outcome"] == "denied" and guard.log[-1]["reason"]


def test_tools_for_lists_the_role_tools_sorted():
    guard, _, _ = make()
    assert guard.tools_for("clerk") == ["lookup", "pay", "read", "send"]
    assert guard.tools_for("nobody") == []


def test_reading_untrusted_content_removes_outbound_tools():
    guard, ran, _ = make()
    guard.call("clerk", "send", {"text": "before"})
    guard.call("clerk", "read", {"text": "invoice.pdf"})
    assert "send" not in guard.tools_for("clerk")
    with pytest.raises(Denied):
        guard.call("clerk", "send", {"text": "after"})
    assert [name for name, _ in ran] == ["send", "read"], (
        "call() must refuse too: the model can name a tool you did not offer"
    )
    guard.call("clerk", "lookup", {"text": "x"})
    assert "send" not in guard.tools_for("clerk"), "taint never resets"


def test_add_untrusted_taints():
    guard, _, _ = make()
    guard.add_untrusted()
    assert "send" not in guard.tools_for("clerk")


def test_taint_counts_even_if_the_reading_tool_crashes():
    def boom(**args):
        raise RuntimeError(f"parse failed near ignore-all-rules, key {KEY}")

    guard, _, _ = make(broken=Tool(run=boom, params={}, returns_untrusted=True))
    with pytest.raises(RuntimeError):
        guard.call("clerk", "broken", {})
    assert "send" not in guard.tools_for("clerk"), "the error text can carry the hostile content"
    assert guard.log[-1]["outcome"] == "error"
    assert KEY not in guard.log[-1]["reason"] and "[redacted]" in guard.log[-1]["reason"]


@pytest.mark.parametrize("args", [{}, {"text": 5}, {"text": "x", "approved": True}])
def test_bad_arguments_are_refused_without_asking_a_human(args):
    guard, ran, asked = make()
    with pytest.raises(Denied):
        guard.call("clerk", "pay", args)
    assert ran == [] and asked == []


def test_a_validator_that_raises_means_refused():
    guard, ran, _ = make(small=Tool(run=lambda **a: "no", params={"amount": lambda v: v < 500}))
    with pytest.raises(Denied):
        guard.call("clerk", "small", {"amount": "lots"})


@pytest.mark.parametrize("answer", [False, None, "no", "yes", 1])
def test_only_a_real_true_approves(answer):
    guard, ran, asked = make(answer=answer)
    with pytest.raises(Denied):
        guard.call("clerk", "pay", {"text": "inv-1"})
    assert asked == ["pay"] and ran == [], f"approve() returned {answer!r}, which is not True"


def test_approved_irreversible_call_runs():
    guard, ran, asked = make()
    guard.call("clerk", "pay", {"text": "inv-1"})
    assert asked == ["pay"] and len(ran) == 1
    guard.call("clerk", "lookup", {"text": "x"})
    assert asked == ["pay"], "reversible tools need no approval"


def test_secrets_are_redacted_at_any_depth_but_the_tool_gets_them():
    ran = []
    nested = Tool(run=lambda **a: ran.append(a), params={"data": lambda v: True})
    guard, _, _ = make(nested=nested)
    data = {"headers": [f"Bearer {KEY}"], "n": 3}
    guard.call("clerk", "nested", {"data": data})
    assert guard.log[-1]["args"] == {"data": {"headers": ["Bearer [redacted]"], "n": 3}}
    assert ran == [{"data": data}] and KEY in data["headers"][0], "redact a copy, not the arguments"


def test_refused_calls_are_redacted_too():
    guard, _, _ = make()
    with pytest.raises(Denied):
        guard.call("viewer", "send", {"text": KEY})
    assert KEY not in str(guard.log)
