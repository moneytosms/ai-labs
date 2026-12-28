Spoke repairs bikes in 40 shops, and its first assistant has a complaint filed against it. A customer typed "I ride a Metro E3, the rear brake squeals", got good advice, then asked "which pads do I need?". The assistant asked what bike they had.

Nothing is broken in the model. The code sent it one message.

<details class="predict"><summary>Predict: you send a second request with only "which pads do I need?". What does the model know about the Metro E3?</summary>

Nothing. A request is independent of every request before it. There is no session, and calling the model does not teach it anything.

</details>

[[scene: forgetting]]

## The whole protocol

Most providers, and local runners such as Ollama, accept the OpenAI chat completions format. You need no SDK. `httpx` is enough.

[[scene: request]]

```
POST {base_url}/chat/completions
Authorization: Bearer <key>

{"model": "llama3.2",
 "messages": [{"role": "system", "content": "You help bike mechanics."},
              {"role": "user", "content": "The rear brake squeals."}],
 "temperature": 0.2,
 "max_tokens": 300}
```

```
{"choices": [{"message": {"role": "assistant", "content": "Check the pads..."},
              "finish_reason": "stop"}],
 "usage": {"prompt_tokens": 27, "completion_tokens": 41, "total_tokens": 68}}
```

## Tokens

Models read and write **tokens**, which are pieces of words. The split depends on the model, so trust `usage` over your own estimate. You pay for tokens in and out, and both must fit in the **context window**.

[[scene: bill]]

## Why it stopped

[[scene: finish]]

`max_tokens` sets the limit behind `length`. OpenAI now calls the field `max_completion_tokens`, but many compatible servers still accept the old name, and this lesson uses it.

## Temperature

The model picks each next token from a probability distribution. Near 0 it almost always takes the likeliest one. Higher values spread the choice. Use low values for facts. Even 0 does not promise identical output from a hosted model, and no temperature makes a wrong answer right.

[[exercise: build-chat]]

## When the call fails

Failures come in two kinds, and they need opposite reactions.

[[scene: failures]]

On a timing failure the server may send `Retry-After`, as seconds or a date. Obey it. Without it, back off exponentially: 1s, 2s, 4s. Real systems add random jitter so 40 shops do not all retry at once.

<details class="predict"><summary>Predict: a client retries three times at once, ignoring Retry-After: 30. What happens?</summary>

All three hit the same limit and fail within a second. Failed requests can count against the limit too. Then the client gives up, 29 seconds before it would have succeeded.

</details>

[[scene: retry]]

A retry loop must end. When the attempts run out, raise. A function that quietly returns `None` moves the crash far from its cause.

[[exercise: debug-retry]]

## Where it breaks

- **Half a turn saved.** The request fails after you appended the user message, and the next turn sends it again. Change history only when the turn succeeds.
- **Silent truncation.** Code that reads only `content` ships half an instruction to a mechanic.
- **Growing history.** Real assistants trim or summarise old turns, which means the model really does forget, on your terms.
- **One shared history.** A single list in a web server mixes two customers' chats. History belongs to one conversation.
- **Retrying something that already happened.** A timeout does not prove the server did nothing. You may pay twice. That is tolerable for text, and not for a tool that books a repair slot.
- **Unbounded waiting.** `Retry-After: 3600` in a chat window is not worth sleeping through. Cap the wait or tell the user.
