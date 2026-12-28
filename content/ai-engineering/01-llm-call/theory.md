Spoke repairs bikes in 40 shops, and its first assistant has a complaint filed against it. A customer typed "I ride a Metro E3, the rear brake squeals." The assistant gave good advice. The customer then asked "which pads do I need?" and the assistant asked what bike they had.

Nothing is broken in the model. The code sent it one message.

## The whole protocol

Most model providers, and local runners such as Ollama, accept the OpenAI chat completions format. It is one POST:

```
POST {base_url}/chat/completions
Authorization: Bearer <key>

{"model": "llama3.2",
 "messages": [{"role": "system", "content": "You help bike mechanics."},
              {"role": "user", "content": "The rear brake squeals."}],
 "temperature": 0.2,
 "max_tokens": 300}
```

and one JSON response:

```
{"choices": [{"message": {"role": "assistant", "content": "Check the pads..."},
              "finish_reason": "stop"}],
 "usage": {"prompt_tokens": 27, "completion_tokens": 41, "total_tokens": 68}}
```

You need no SDK. `httpx` is enough.

<details class="predict"><summary>Predict: you send a second request with only "which pads do I need?". What does the model know about the Metro E3?</summary>

Nothing. A request is independent of every request before it. There is no session, and calling the model does not teach it anything. "Memory" in a chat product is the client, or a service in front of the model, putting old text back into the new request.

</details>

So a conversation is a list you keep. Each turn you send the whole list plus the new user message, then append the assistant's reply.

![Each request resends all earlier messages](assets/history.svg)

## Tokens

Models read and write tokens, which are pieces of words. In English a token averages a few characters, but the exact split depends on the model, so trust `usage` over your own estimate. You pay for `prompt_tokens` and `completion_tokens`, and both count against the context window, the most one request can hold.

Resending history means every turn pays for all earlier turns again. Long chats get slow and expensive, and eventually do not fit.

## Why it stopped

`finish_reason` says why generation ended:

| Value | Meaning |
|---|---|
| `stop` | The model finished, or hit a stop sequence you gave |
| `length` | A token limit cut it off |
| `content_filter` | Content was withheld |
| `tool_calls` | The model wants to call a tool (next lessons) |

`length` is the dangerous one. The status is 200 and the text looks fine until you notice it ends mid-sentence. "Tighten the stem bolts to 5 Nm, but never" is worse than no answer.

`max_tokens` sets that limit. OpenAI now calls the field `max_completion_tokens` and marks `max_tokens` deprecated, but many compatible servers still accept the old name, and this lesson uses it.

## Temperature

The model picks each next token from a probability distribution. `temperature` controls how adventurous the pick is. Near 0 it almost always takes the likeliest token. Higher values spread the choice out. Use low values for facts and extraction. Even 0 does not promise identical output from a hosted model, and no temperature makes a wrong answer right.

[[exercise: build-chat]]

## When the call fails

A network call fails in two kinds of ways, and they need opposite reactions.

Some failures are about **timing**: `429 Too Many Requests` (rate limit), `500`, `502`, `503` and `504` (the server or something in front of it is struggling). The same request may work shortly.

Others are about **what you sent**: `400` (bad body, or too long for the context window), `401` (bad key), `404` (wrong URL or model). Sending it again wastes time and hides the real error.

For timing failures, the server may send `Retry-After`, saying how long to wait. It can be a number of seconds or a date. Obey it. Without it, back off exponentially: 1s, 2s, 4s. Real systems add random jitter so that 40 shops do not all retry at the same instant.

<details class="predict"><summary>Predict: a client retries three times at once, ignoring Retry-After: 30. What happens?</summary>

All three hit the same limit and fail within a second. Failed requests can count against the limit too, so the client may make its wait longer. Then it gives up, 29 seconds before it would have succeeded.

</details>

And a retry loop must end. When the attempts run out, raise. A function that quietly returns `None` moves the crash somewhere else, far from its cause.

[[exercise: debug-retry]]

## Where it breaks

- **Half a turn saved.** The request fails after you appended the user message. The next turn sends two user messages in a row, or the same question five times. Change history only when the turn succeeds.
- **Silent truncation.** Code that reads only `content` ships half an instruction to a mechanic.
- **Growing history.** Turn 200 no longer fits the context window and returns 400. Real assistants trim or summarise old turns, which means the model really does forget, on your terms.
- **One shared history.** A single list in a web server mixes two customers' chats. History belongs to one conversation.
- **Retrying something that already happened.** A timeout does not prove the server did nothing. You may pay twice. That is tolerable for text, and not for a tool that books a repair slot.
- **Unbounded waiting.** `Retry-After: 3600` in a chat window is not worth honouring by sleeping. Cap the wait or tell the user.
