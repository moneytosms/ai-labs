A customer at Spoke wants an inner tube. The front desk screen says **"None in stock"**. The mechanic walks to the shelf and finds fourteen.

The screen does not count tubes itself. It asks another program, the stock service, which may run on a computer far away. Something went wrong in that conversation, and to find it you need to know how programs talk.

## Ask and answer

Most programs talk over **HTTP**, the set of rules browsers and servers use to send each other messages. Your browser uses it to fetch a page. One side sends a **request**, the other sends back a **reply**.

[[scene: round-trip]]

## What is in a request

- **Method**: what kind of asking. `GET` means "give me". `POST` means "here is something, handle it".
- **Address**: which service, and what on it: `https://stock.spoke.example/stock?part=inner-tube`.
- **Headers**: labeled notes, such as who is asking.
- **Body**: the data you hand over. A `GET` usually has none.

The reply has headers and a body too. Its body is often **JSON**, text that looks much like a Python dictionary:

```
{"part": "inner-tube", "in_stock": 14}
```

It is still only text until your program parses it.

[[exercise: read-reply]]

## Calling from Python

The `httpx` library sends requests. A client remembers the service's address:

```python
import httpx

client = httpx.Client(base_url="https://stock.spoke.example")
reply = client.get("/hours", params={"shop": "north"}, timeout=2)
print(reply.status_code)  # 200
print(reply.json())       # {"open": "09:00"}
```

`timeout=2` means: if the service goes quiet for 2 seconds, give up and raise an error. A person at a desk cannot wait forever.

To **raise** an error means to stop the current function and hand an error to the code that called it. Python calls that error an **exception**. If no code deals with it, the program stops and prints it. Code that expects a problem wraps the risky call in `try:` and names the exception to handle under `except`.

## Who is asking

The stock service is not open to strangers. You prove who you are with an **API key**, sent in a header:

```python
headers={"Authorization": f"Bearer {api_key}"}
```

`Bearer` is the name of the scheme. It tells the service that whoever holds the key is let in, and the key follows after a space.

Treat the key like a password. Never type it into your code: code gets shared and copied, and old versions are kept. Read it from outside instead, for example `os.environ["STOCK_API_KEY"]`, a value set on the computer that runs the program.

Putting the pieces together:

[[scene: parts]]

## The answer can be no

<details class="predict"><summary>Predict: the service has a problem and replies with status 500. Does client.get raise an error?</summary>

No. As far as `httpx` is concerned, a reply arrived, so the call succeeded. The next paragraphs show how to make a bad reply stop your code.

</details>

Every reply starts with a **status code**. The first digit tells you who has to act.

- **200 to 299**: success.
- **400 to 499 (4xx)**: your request is the problem. The key is wrong, the address is wrong, or the part does not exist. Sending the same request again gets the same no.
- **500 to 599 (5xx)**: the service failed. The request may be fine, and trying again later may work.

[[scene: codes]]

Your code has to look at the status. `reply.raise_for_status()` does that for you: it does nothing on a success, and for any 4xx or 5xx it raises an exception, so the function stops before it reads a count from a broken reply. Call it before you read the body.

There is also the case with no code at all: the service is unreachable or too slow. Then `httpx` raises an exception, and `httpx.TransportError` is the name of the exception that covers both.

[[exercise: ask-stock]]

## The screen that lied

Now the bug from the start. Someone wrote the screen so that it always shows something, whatever happens. Run the check and see what it says when things go wrong.

[[exercise: honest-errors]]

"We have none" and "we could not find out" lead to different actions. The first means order more. The second means try again or go and look.

## Where it breaks

- **Failure dressed as data.** Returning `0`, `None` or an empty list on error. Everything downstream believes it.
- **Catching every error.** `except Exception` also hides your own typos, and they look like an outage.
- **Reading the body first.** An error reply often has a different shape, or is an HTML page that is not JSON at all.
- **No time limit.** `httpx` waits up to 5 seconds of silence by default. Other libraries may wait much longer, or forever.
- **Retrying a 4xx.** The same wrong request gets the same no.
- **A leaked key.** Deleting the line is not enough. The key must be cancelled and a new one made.
