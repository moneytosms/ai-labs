"""Print recall on the sample questions, then answer one from the manuals."""

import os

import httpx
from manuals import CASES, CHUNKS
from search import recall_at_k, search

for k in (1, 3):
    print(f"recall@{k}: {recall_at_k(CHUNKS, CASES, k):.2f}")

question = input("question> ")
ids = search(CHUNKS, question)
print(f"retrieved: {ids}")
if not ids:
    raise SystemExit("Not in the manuals")
texts = {c["id"]: c["text"] for c in CHUNKS}
sources = "\n".join(f"[{i}] {texts[i]}" for i in ids)
system = (
    "Answer only from the sources. Cite the source id. "
    'If they do not contain the answer, say "Not in the manuals".\n\n' + sources
)

key = os.environ.get("LAB_API_KEY")
response = httpx.post(
    os.environ["LAB_BASE_URL"].rstrip("/") + "/chat/completions",
    headers={"Authorization": f"Bearer {key}"} if key else {},
    json={
        "model": os.environ["LAB_MODEL"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ],
        "temperature": 0,
    },
    timeout=120,
)
response.raise_for_status()
print(response.json()["choices"][0]["message"]["content"])
