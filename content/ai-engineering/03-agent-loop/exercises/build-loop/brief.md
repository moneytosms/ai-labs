# Write the tool loop

Spoke's assistant needs to check stock and book repair slots. Write the loop that lets it, in `agent.py`.

[[scene: one-turn]]

`run_agent(model, tools, messages, max_steps)`

- `model(messages)` returns one assistant message as a dict, in the format shown in the lesson. `tool_calls` may be missing, `None` or empty when the model just answers.
- `tools` maps a tool name to a Python function that takes the arguments as keywords.
- `messages` is the history. Append every new message to it: each assistant message, then one `{"role": "tool", "tool_call_id": ..., "content": ...}` per call, in order.
- Return the text of the first reply that asks for no tools.

`content` of a tool message is always a string. If the tool returns a string, use it as is. Otherwise encode it as JSON.

Things that go wrong must not crash the loop. In each case the content starts with `error:` and says what happened:

| Problem | The message must mention |
|---|---|
| no tool has that name | the name |
| `arguments` is missing, `null`, not valid JSON, or not a JSON object | that it is the arguments |
| `arguments` names a parameter the tool does not take | that parameter's name |
| the tool raises | the exception's message |

**The limit.** `max_steps` is the most times you may call the model. If the last allowed reply still asks for tools, do not run them: nobody would read the result, and an action would happen that no one hears about. Still give each call id a result, starting with `error:`, then raise `StepLimitError`.

The tests use a scripted fake model. `main.py` runs your loop against a real one with `lab run`.
