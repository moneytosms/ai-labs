"""Measure one real call, then estimate 40 shops from it."""

import os
import time

import httpx
from estimator import (
    Call,
    Limits,
    Prices,
    Team,
    concurrency,
    first_limit,
    monthly_cost,
    peak_request_rate,
    tokens_per_minute,
)

# Placeholders. Use your provider's published prices and your account's limits.
PRICES = Prices(input=3.0, cached_input=0.3, output=15.0)
LIMITS = Limits(rpm=80, itpm=100_000, otpm=20_000)
SHOPS = Team(
    users=200,
    questions_per_user_per_day=30,
    calls_per_question=2,
    active_hours=10,
    peak_factor=3,
)

started = time.monotonic()
reply = httpx.post(
    f"{os.environ['LAB_BASE_URL'].rstrip('/')}/chat/completions",
    headers={"Authorization": f"Bearer {os.environ.get('LAB_API_KEY', '')}"},
    json={
        "model": os.environ["LAB_MODEL"],
        "messages": [{"role": "user", "content": "How do I true a bicycle wheel? Be brief."}],
    },
    timeout=120,
)
reply.raise_for_status()
latency = time.monotonic() - started
usage = reply.json()["usage"]
cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
call = Call(usage["prompt_tokens"], cached, usage["completion_tokens"])

rate = peak_request_rate(SHOPS)
name, max_rate = first_limit(call, LIMITS)
print(f"one call: {call}, {latency:.1f}s")
print(f"peak: {rate:.2f} calls/s, {concurrency(rate, latency):.1f} in flight")
print(f"tokens per minute at peak: {tokens_per_minute(rate, call)}")
print(f"first limit: {name}, full at {max_rate:.2f} calls/s")
print(f"month (26 days): ${monthly_cost(200 * 30 * 2 * 26, call, PRICES):,.0f}")
