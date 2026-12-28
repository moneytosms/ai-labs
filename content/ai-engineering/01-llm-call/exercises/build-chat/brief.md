# A conversation that remembers

Spoke's assistant forgets the bike between messages. Write the class that stops that, in `chat.py`.

[[scene: turn]]

`Conversation(client, model, system=None, max_tokens=300, temperature=0.2)` gets an `httpx.Client` whose base URL and key are already set. Implement `send(text)`:

- POST to `chat/completions` with `model`, `messages`, `max_tokens` and `temperature`.
- `messages` is the system prompt (if any), then every earlier successful turn, then the new user message.
- Return the reply text.
- Add the response's `prompt_tokens` and `completion_tokens` to `self.usage`. Every response that reports usage was billed, so count it even if you then reject the reply. Some compatible servers leave `usage` out: then add nothing and carry on as normal.
- If `finish_reason` is `"length"`, raise `TruncatedReply`.
- If the server answers with an error status, raise `httpx.HTTPStatusError`.
- A turn that raises leaves `self.messages` exactly as it was.

The tests use a fake server, so no model or key is needed. When they pass, `lab run` starts `main.py`, a chat loop against your real endpoint.
