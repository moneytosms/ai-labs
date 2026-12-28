# Write the tool loop

You can answer one tool call, safely. Now write the loop around it, in `agent.py`.

[[scene: one-turn]]

`run_agent(model, tools, messages, max_steps)`

- `model(messages)` returns one assistant message as a dict, in the format shown in the lesson. `tool_calls` may be missing, `None` or empty when the model just answers.
- `tools` maps a tool name to a Python function that takes the arguments as keywords.
- `messages` is the history. Append every new message to it: each assistant message, then one `{"role": "tool", "tool_call_id": ..., "content": ...}` per call, in order.
- Return the text of the first reply that asks for no tools.

You do not have to handle bad calls again. `calls.py` already has `run_call(tools, call)`: it runs one call and returns the string for `content`, errors included. It is the job you did in the last step.

A small run, so you can see the shape. The model asks for stock once, then answers:

```
user       Any 10-speed chains?
assistant  tool_calls: check_stock (call_1)
tool       call_1: {"in_stock": 4}
assistant  Yes, four.              <- run_agent returns this text
```

**The limit.** `max_steps` is the most times you may call the model. If the last allowed reply still asks for tools, do not run them: nobody would read the result, and an action would happen that no one hears about. Still give each call id a result, starting with `error:`, then raise `StepLimitError`.

With `max_steps=2`, where the model asks for tools both times, the messages end like this:

```
user       Any 10-speed chains? Book one at 9:00.
assistant  tool_calls: check_stock (call_1)
tool       call_1: {"in_stock": 4}
assistant  tool_calls: book_repair (call_2)
tool       call_2: error: step limit reached, book_repair was not run
```

Then `StepLimitError` is raised. `book_repair` never ran.

**Done** when every test passes. Build it in two goes: the loop first, then the limit.

The tests use a pretend model that replays fixed replies. `main.py` runs your loop against a real one with `lab run`.
