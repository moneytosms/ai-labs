"""Chat with a real model. Ctrl-D or an empty line quits."""

import os

import httpx
from chat import Conversation, TruncatedReply

key = os.environ.get("LAB_API_KEY")
client = httpx.Client(
    base_url=os.environ["LAB_BASE_URL"],
    headers={"Authorization": f"Bearer {key}"} if key else {},
    timeout=120,
)
chat = Conversation(client, os.environ["LAB_MODEL"], system="You help bike mechanics. Be brief.")

while True:
    try:
        text = input("you> ")
    except EOFError:
        break
    if not text:
        break
    try:
        print(chat.send(text))
    except (TruncatedReply, httpx.HTTPError) as error:
        print(f"[{type(error).__name__}] {error}")
    print(f"[tokens so far: {chat.usage}]")
