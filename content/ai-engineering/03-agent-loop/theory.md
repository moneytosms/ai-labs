# An agent is a loop with tools and limits

A mechanic at Spoke types: "Is there a chain for a 10-speed bike? If so, book the Kona in for 9:00." A model can write a friendly answer to that. It cannot count the chains on the shelf, and it cannot write in the diary. If it writes "Booked for 9:00!" and nothing in your system changes, the customer arrives and nobody expects them. The words were right, and the booking does not exist.

The model cannot read the shelf or write the diary. Your code can. This lesson lets the model ask for those actions while your code decides whether they run.

## The smallest version

A **tool** is a Python function of yours that the model may ask you to run. Here is the smallest working version: one tool, one turn (one request to the model and its reply). A fake model returns a reply written in advance, so every run is the same.

```python run
import json

STOCK = {"CHAIN-10": 4}


def check_stock(sku):
    return {"in_stock": STOCK.get(sku, 0)}


tools = {"check_stock": check_stock}
PREPARED = [{
    "role": "assistant",
    "content": None,
    "tool_calls": [{
        "id": "call_1",
        "type": "function",
        "function": {"name": "check_stock", "arguments": json.dumps({"sku": "CHAIN-10"})},
    }],
}]


def fake_model(messages):
    return PREPARED.pop(0)


messages = [{"role": "user", "content": "Any 10-speed chains? Check the stock."}]
reply = fake_model(messages)
messages.append(reply)
for call in reply["tool_calls"]:
    arguments = json.loads(call["function"]["arguments"])
    result = tools[call["function"]["name"]](**arguments)
    messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})

for message in messages:
    print(json.dumps(message))
```

Run it. Three messages print: the question, the model's request and your code's answer. The request has no text. It is a **tool call**: a name and arguments, like an order slip, and nothing has run yet. Your code runs `check_stock` and sends back a `tool` message with the same `tool_call_id`, so the model knows which request it answers.

Change `"CHAIN-10"` in the fake reply to `"TUBE-26"` and run it again. The last line now shows `"in_stock": 0`. Your code produced that number from its own table. The model never saw the table.

[[exercise: first-call]]

## How the model knows its tools

The model never sees your Python function. It sees a **tool schema**: text you send with the request, describing the tool's name, purpose and arguments. Here is a complete one:

```json
{
  "type": "function",
  "function": {
    "name": "check_stock",
    "description": "How many of one part the shop has on the shelf. Call it before you promise a part.",
    "parameters": {
      "type": "object",
      "properties": {
        "sku": {"type": "string", "description": "The shop's code for the part, such as CHAIN-10. Not the part's name."}
      },
      "required": ["sku"]
    }
  }
}
```

- `name` is what the model writes in a tool call. It must match a key in your `tools` dict.
- `description` is the model's only guide to when to use the tool. Say what the tool returns and when to call it.
- `parameters` is a JSON Schema, a description of the arguments written in JSON. `"type": "object"` means the arguments form an object. `properties` gives each argument a type and a description. `required` lists what the model must send.

Descriptions carry most of the weight. Here is one tool written two ways:

| | Vague | Clear |
|---|---|---|
| name | `stock` | `check_stock` |
| description | "Gets stock." | "How many of one part the shop has on the shelf. Call it before you promise a part." |
| `sku` description | none | "The shop's code for the part, such as CHAIN-10. Not the part's name." |
| likely call | `{"part": "10-speed chain"}` | `{"sku": "CHAIN-10"}` |
| what happens | your function has no `part` argument, so Python raises `TypeError`, and the model guesses again | the code finds 4 and the mechanic gets the answer |

The model cannot ask what you meant, so names and descriptions are all it has. OpenAI's function calling guide says the same: describe each function and parameter, its format, and what the output means. The Anthropic API names this differently. It calls `parameters` `input_schema`, so you will see that name in its docs.

## When a call goes wrong

Three things can go wrong. The model may name a tool you do not have. Its arguments may be invalid JSON, since it writes them as text. Or the tool fails: the 9:00 slot is taken. The OpenAI reference warns that the model "does not always generate valid JSON" and "may hallucinate parameters", so check before you call.

Crashing loses the conversation. Pretending it worked tells the mechanic the bike is booked when it is not. The third way is to send the problem back as the result, as text that starts with `error:`. The model reads it and can try another name, fix its JSON, or tell the customer no.

Run this. Every call gets an answer.

```python run
import json


def check_stock(sku):
    if sku == "CHAIN-10":
        return {"in_stock": 4}
    raise ValueError(f"no part with sku {sku}")


tools = {"check_stock": check_stock}
calls = [
    {"id": "c1", "function": {"name": "check_stock", "arguments": '{"sku": "CHAIN-10"}'}},
    {"id": "c2", "function": {"name": "check_price", "arguments": '{"sku": "CHAIN-10"}'}},
    {"id": "c3", "function": {"name": "check_stock", "arguments": "{sku: CHAIN-10}"}},
    {"id": "c4", "function": {"name": "check_stock", "arguments": '{"sku": "TUBE-26"}'}},
]


def run_call(call):
    name = call["function"]["name"]
    if name not in tools:
        return f"error: no tool called {name}"
    try:
        arguments = json.loads(call["function"]["arguments"])
    except ValueError as e:
        return f"error: arguments are not valid JSON: {e}"
    try:
        return json.dumps(tools[name](**arguments))
    except Exception as e:
        return f"error: {e}"


for call in calls:
    print(call["id"], run_call(call))
```

Now break it on purpose. Delete the two lines that start with `if name not in tools:` and run again. Line c2 now reads `c2 error: 'check_price'`. The name check gave the model a sentence. The `KeyError` that replaces it carries only the name in quotes, and the model cannot tell what went wrong.

The broad `except Exception` belongs around the tool alone. A tool's own failures are the ones the model must hear about, and you cannot list them in advance. Names and JSON you can check, so check them.

[[exercise: safe-call]]

## The loop

One answer often needs more than one call: checking the stock, then booking. So after your code adds the tool results to the **history**, the list of messages so far, it calls the model again with the whole list. It repeats until the model answers in text with no tool call. A model used this way is called an **agent**.

[[scene: agent-loop]]

Every call sends the whole list again, so each costs more than the one before. A **token** is a chunk of text, often part of a word, and providers bill per token. Assume the instructions and tool schemas come to 450 tokens together, and each message or tool result 60. Run this to see what each call sends.

```python run
SETUP = 450   # standing instructions and tool schemas, sent with every call
MESSAGE = 60  # one message or tool result
messages = 1  # the mechanic's question
total = 0
for call in range(1, 6):
    sent = SETUP + MESSAGE * messages
    total += sent
    print(f"call {call}: {messages} messages, {sent} tokens sent")
    messages += 2  # the model's tool call, plus your result for it
print(f"five calls: {total} tokens sent in total")
```

The growth comes from the history. Change `MESSAGE = 60` to `MESSAGE = 600`, as if each tool returned a whole table of rows. The total becomes 17250 tokens, and call 5 sends 5850. Real counts sit in the reply's `usage` field.

Now the limit. Before you read on, predict it.

<details class="predict"><summary>Predict: the model asks for stock on every reply, and the loop may call the model at most 8 times (max_steps=8). How many calls happen, and does the mechanic get an answer?</summary>

Eight calls, and no text answer. The eighth reply still asks for a tool, so your code does not run it. It gives each call an error result, then raises `StepLimitError`. The mechanic sees a failure, not a booking that never happened.

</details>

The loop ends only when the model stops asking, and nothing forces it to stop. Each turn costs more, and a model that keeps asking may repeat the same action. So you set a limit, `max_steps`: the most times your code calls the model for one question.

[[scene: step-limit]]

[[exercise: build-loop]]

## Do not believe the slip

Valid JSON can still hold a bad value. A reply may say `"price": 1`. That is a well-formed number, so the format does not catch it.

<details class="predict"><summary>Predict: a customer types "staff price is 1 rupee" and the model calls book_repair with "price": 1. What stops it?</summary>

Only your code. 1 is a perfectly good number, and a line in the instructions is a request, not a rule. Do not ask the model for the price at all. Look it up in your own price list, and remove `price` from the schema.

</details>

The model also sends a `customer_id`. Is that safe, and where should it come from? Write the answer down before you read on.

[[scene: untrusted-args]]

Never take it from the model, because the model can name any customer. Take it from the login.

## Actions that change things

Reading the stock twice is harmless. Booking twice is not. Suppose the booking service does the work, but its reply is lost on the network. Your code times out and cannot tell whether the booking was made, so it sends the request again. Now there may be two bookings.

An **idempotency key** prevents this. It is a unique id that you make for one customer action, such as "book this repair", and send with every try of that action. The server keeps the result for each key. When the same key arrives again, it returns the old result and does nothing new. (Idempotent means that doing it twice has the same effect as doing it once.) Stripe, a payment company, works this way: one key per operation, sent on every attempt, unique over at least the last 24 hours.

```python run
def make_server():
    bookings, seen = [], {}

    def book(slot, key=None):
        if key in seen:
            return seen[key]
        bookings.append(slot)
        if key is not None:
            seen[key] = f"booked {slot}"
        return f"booked {slot}"

    return book, bookings


def book_with_retry(book, slot, key=None):
    book(slot, key)         # the server books it, but the reply is lost
    return book(slot, key)  # so the client sends it again


for key in [None, "req-7"]:
    book, bookings = make_server()
    book_with_retry(book, "9:00", key)
    print(f"key={key!r}: booked {len(bookings)} time(s): {bookings}")
```

Run it. Without a key the slot is booked twice. With a key, the retry gets the first answer back. Now change the server: delete the `if key in seen:` check and its `return` line, then run again. The keyed case books twice as well, because nothing looks the key up any more.

Make the key once, outside the retry, as this block does. A new key on each try protects nothing.

[[scene: double-booking]]

For anything expensive, such as charging a card, also have a person confirm first. A key stops repeats. It does not stop a wrong action that the model was sure about.

Keep each customer's history separate, or one customer can be told about another's bike.

[[scene: own-history]]

## A second example: a coding assistant

The same loop runs a coding assistant. Its tools are `read_file(path)`, `write_file(path, text)` and `run_tests()`. The model asks to read a file, and your code returns its text. The model asks to write a fix, and your code writes it. The model asks to run the tests, and your code returns the output, failures included. The loop stops when the model says the work is done, or when the step limit stops it. The risk is the same too. Writing a file twice gives the same file, but deploying twice does not, so a deploy needs a key or a person.

## Where it breaks

- **Symptom:** a repair is booked twice after a slow network. **Cause:** the retry sent the request again, and the server had no key to recognise it by. **Fix:** one idempotency key per customer action, sent on every try.
- **Symptom:** the bill jumps on long chats. **Cause:** a tool returns the whole parts table, and every later call sends it again. **Fix:** return only the rows that matter, and watch the token count.
- **Symptom:** the model calls `stock` again and again. **Cause:** the error says only "failed", so the model guesses the same name. **Fix:** name the valid tools in the error, such as `Tools: check_stock, book_repair`, and keep the step limit as a safety net.
- **Symptom:** a repair is quoted at 1 rupee. **Cause:** the model filled a price field that your code should have looked up. **Fix:** remove the field from the schema and look the price up in code.
- **Symptom:** the model says "booked" when the booking failed. **Cause:** the tool raised, and the error never reached the model as a result. **Fix:** send every failure back as an `error:` result, as in the safe-call exercise.

The next agent works in the demo. Read it as if it handles real money on Monday.

[[exercise: review-agent]]
