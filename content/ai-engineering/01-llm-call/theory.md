Spoke repairs bikes in 40 shops, and its first assistant has a complaint filed against it. A customer typed "I ride a Metro E3, the rear brake squeals", got good advice, then asked "which pads do I need?". The assistant asked what bike they had.

Nothing is broken in the model. Spoke's code sent it one message.

## The smallest call

You have sent an HTTP request with JSON before. Asking a model is the same thing: you send a list of **messages**, and get one message back. Here it is in Python, using the `httpx` library.

```python
import httpx

reply = httpx.post(
    "http://localhost:11434/v1/chat/completions",
    json={"model": "llama3.2", "messages": [{"role": "user", "content": "My rear brake squeals."}]},
)
print(reply.json()["choices"][0]["message"]["content"])
```

It prints the model's advice as text. The address here is a model running on your own computer with a free program called Ollama. A hosted model has another address and needs your API key. This shape of request is called the OpenAI chat completions format, and many providers accept it.

Each message has a `role`, saying who is speaking: `user` is the person, `assistant` is the model, and `system` holds your standing instructions, such as "You help bike mechanics."

<details class="predict"><summary>Predict: you send a second request with only "which pads do I need?". What does the model know about the Metro E3?</summary>

Nothing. Each request stands alone. Asking a model a question does not teach it anything.

</details>

[[scene: forgetting]]

So the memory has to live in your program. You keep a list of messages, the **history**, and send all of it every time. The first step is making that list.

[[exercise: first-message]]

## More in the reply

The reply is more than text. Follow one conversation through, including a reply that goes wrong:

[[scene: call]]

`temperature` you have met: low for steady answers, higher for varied ones. `max_tokens` is the longest reply you will accept. OpenAI's newer name for it is `max_completion_tokens`. Many other servers still use the old one, as this lesson does.

`finish_reason` says why the model stopped. `stop` means it was done. `length` means it hit `max_tokens`. It matters because a cut-off reply still looks like a normal one.

## You pay for the history

`usage` counts the tokens you sent and the tokens you got back. You pay for both. Because each request carries the whole history, every turn is longer than the one before, and you pay for the old words again. Twice as long a chat costs about four times as much in total.

There is also a ceiling, the **context window**: the most tokens one request can hold.

[[scene: bill]]

Now put memory, counting and the cut-off check together. You start from code that already works and forgets.

[[exercise: build-chat]]

## When the call fails

Sooner or later the server says no. The status code tells you whether asking again can help. `429` (too many requests) and `500`, `502`, `503`, `504` (server trouble) may work later. `400`, `401` and `404` are about what you sent, so they fail the same way again.

Trying again is called a **retry**. The server may include a `Retry-After` header: how long to wait, as a number of seconds or a date. Without it, a good habit is to wait 1 second, then 2, then 4. This doubling is called **backoff**. Real systems also add a little randomness, so 40 shops do not all return at the same instant.

<details class="predict"><summary>Predict: a program retries three times at once, ignoring Retry-After: 30. What happens?</summary>

All three arrive within a second and are refused. Those attempts can count against your limit too. The program gives up 29 seconds before it would have succeeded.

</details>

[[scene: retry]]

Here is the shape of a retry loop, for something unrelated: phoning a supplier whose line is busy.

```python
def phone(call, sleep):
    for attempt in range(3):
        if call() == "answered":
            return "ordered"
        if attempt < 2:
            sleep(60)
    raise RuntimeError("no answer")
```

Notice the last line. When the tries run out, the function raises an error. If it returned nothing, the program would break later, somewhere confusing.

[[exercise: debug-retry]]

## Where it breaks

- **Half a turn saved.** The call fails after you added the question to history, and the next try adds it again. Change history only when a turn succeeds.
- **Cut-off replies.** Code that reads only the text shows a mechanic half an instruction.
- **Long chats.** Real assistants drop or summarise old messages, so the model does forget, on your terms.
- **Shared history.** One list in a web server mixes two customers' chats. Each conversation needs its own.
- **Doing it twice.** If you stop waiting for an answer, the server may still have done the work. Retrying text is harmless apart from cost. Retrying "book a repair slot" books two.
- **Waiting too long.** A customer will not wait an hour because `Retry-After` says 3600. Tell them instead.
