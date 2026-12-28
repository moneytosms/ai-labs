import time

import httpx

RETRYABLE = {400, 429, 500, 502, 503, 504}


def ask(
    client: httpx.Client,
    history: list[dict],
    question: str,
    model: str,
    max_attempts: int = 4,
    sleep=time.sleep,
) -> str:
    """Ask the model, retrying while the server is busy."""
    for attempt in range(max_attempts):
        history.append({"role": "user", "content": question})
        response = client.post("chat/completions", json={"model": model, "messages": history})
        if response.status_code in RETRYABLE:
            sleep(2**attempt)
            continue
        response.raise_for_status()
        reply = response.json()["choices"][0]["message"]["content"]
        history.append({"role": "assistant", "content": reply})
        return reply
