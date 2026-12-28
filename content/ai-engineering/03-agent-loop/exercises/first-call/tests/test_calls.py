import json

from calls import answer_call


def check_stock(sku):
    return {"sku": sku, "in_stock": 4}


def ask(call_id, sku):
    function = {"name": "check_stock", "arguments": json.dumps({"sku": sku})}
    return {"id": call_id, "type": "function", "function": function}


def test_the_reply_points_back_at_the_call():
    message = answer_call({"check_stock": check_stock}, ask("call_7", "CHAIN-10"))
    assert message["role"] == "tool", 'the role of a tool result is "tool"'
    assert message["tool_call_id"] == "call_7", "copy the id from the call"


def test_the_content_is_the_result_as_text():
    message = answer_call({"check_stock": check_stock}, ask("call_1", "TUBE-700C"))
    assert isinstance(message["content"], str), "content must be text: use json.dumps"
    assert json.loads(message["content"]) == {"sku": "TUBE-700C", "in_stock": 4}
