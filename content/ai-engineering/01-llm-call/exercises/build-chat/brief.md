# A conversation that remembers

`chat.py` already talks to the model. It also forgets everything after each message, which is Spoke's complaint. Teach it to remember.

[[scene: turn]]

`Conversation` is a small class. `self.messages` is the history and `self.usage` counts tokens. Both are set up for you, and so is the request. You change `send`.

Press Check before you change anything. Some tests already pass. Then take the failing ones in this order:

1. **Remember.** Send `self.messages` plus the new question (your warm-up). After a good reply, add the question and the reply to `self.messages`. The reply is `{"role": "assistant", "content": ...}`.
2. **Count.** The response has `usage`, with `prompt_tokens` and `completion_tokens`. Add both to `self.usage`. Some servers leave `usage` out: then add nothing and carry on.
3. **Refuse half answers.** `data["choices"][0]["finish_reason"] == "length"` means the reply was cut off. Then `raise TruncatedReply("cut off")`. Count its tokens first, because you paid for them.
4. **Keep failures out.** If `send` raises for any reason, `self.messages` must be as it was before.

An error status already raises `httpx.HTTPStatusError`, thanks to `response.raise_for_status()`.

**Success:** Check shows `7 passed`. The tests use a pretend server, so you need no model and no key. Then `lab run build-chat` chats with your real model, and it remembers.
