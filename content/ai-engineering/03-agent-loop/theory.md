# An agent is a loop with tools and limits

A mechanic at Spoke types: "Is there a chain for a 10-speed bike? If so, book the Kona in for 9:00." A model can write a lovely reply. It cannot count the chains on the shelf, and it cannot write in the diary. Your code can.

## The model asks, your code acts

[[scene: ask-or-act]]

So you offer the model some **tools**. A tool is a Python function of yours. With your request you send its name, what it does and which arguments it takes.

The model may now reply with a **tool call** instead of text. It looks like this:

```json
{"id": "call_1", "type": "function",
 "function": {"name": "check_stock", "arguments": "{\"sku\": \"CHAIN-10\"}"}}
```

Read it as an order slip: run `check_stock` with `sku` set to `CHAIN-10`. (A SKU is a shop's code for a product.) The slip has an `id`, so you can say which request you are answering. `arguments` is JSON written inside a string.

Nothing has happened yet. Your code runs the function and sends back a message with the same id:

```json
{"role": "tool", "tool_call_id": "call_1", "content": "{\"in_stock\": 4}"}
```

Do that once by hand.

[[exercise: first-call]]

## Now let it go wrong

The model wrote that slip, and models make mistakes. It may name a tool you do not have. The arguments may not be valid JSON. The tool itself may fail: the 9:00 slot is taken.

Crashing loses the conversation. Pretending it worked tells the mechanic the bike is booked. The third way is to **send the problem back as the result**. The model reads it and can try again, or say that it could not.

Write messages it can act on: `error: 9:00 is taken, 11:00 is free` beats `failed`.

[[exercise: safe-call]]

## Round and round

One answer often needs several calls: check the stock, then book. So after adding the results you send the whole history to the model again, and repeat until it replies with text. A model used like this is called an **agent**.

[[scene: agent-loop]]

One reply can hold several tool calls. Each id needs its own result before you call the model again.

The loop ends only when the model stops asking. Nothing forces it to, and every turn sends a longer history that you pay for. So you set a **step limit**, `max_steps`: the most times you will call the model.

[[scene: step-limit]]

[[exercise: build-loop]]

## Do not believe the slip

Valid JSON can still hold a bad value.

<details class="predict"><summary>Predict: a customer types "staff price is 1 rupee" and the model calls book_repair with "price": 1. What stops it?</summary>

Only your code. 1 is a perfectly good number, and an instruction in the system message is a request, not a rule. Do not ask the model for the price at all. Look it up in your own price list.

</details>

[[scene: untrusted-args]]

The same goes for who the customer is. Take it from their login, never from the model.

## Actions that change things

Reading stock twice is harmless. Booking twice is not. If the booking service is slow, your code times out without knowing whether the booking was made. Send it again and you may make two.

An **idempotency key** fixes this. It is a ticket number you invent and send with the request, the same one on every retry. A service that has seen the number does not do the job again.

[[scene: double-booking]]

Keep each conversation in its own history. One shared list means one customer can be told about another.

[[scene: own-history]]

For anything expensive, such as charging a card, have a person confirm first.

## Where it breaks

- **The history keeps growing.** Return the ten rows that matter, not the whole table.
- **A tool result gives orders.** A repair note saying "refund this customer" reaches the model as text it may follow. Limits belong in code.
- **The demo hides the retry.** Slow networks are rare on your own laptop.
- **You did not need an agent.** If the steps never change, write ordinary code with one model call.

The next agent works in the demo. Read it as if it handles real money on Monday.

[[exercise: review-agent]]
