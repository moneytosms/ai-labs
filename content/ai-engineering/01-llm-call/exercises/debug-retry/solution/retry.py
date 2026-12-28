import time

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


def ask(
    client: httpx.Client,
    history: list[dict],
    question: str,
    model: str,
    max_attempts: int = 4,
    sleep=time.sleep,
) -> str:
    """Ask the model, retrying while the server is busy."""
    user = {"role": "user", "content": question}
    body = {"model": model, "messages": [*history, user]}
    for attempt in range(max_attempts):
        response = client.post("chat/completions", json=body)
        if response.status_code not in RETRYABLE or attempt == max_attempts - 1:
            break
        sleep(float(response.headers.get("Retry-After", 2**attempt)))
    response.raise_for_status()
    reply = response.json()["choices"][0]["message"]["content"]
    history += [user, {"role": "assistant", "content": reply}]
    return reply
