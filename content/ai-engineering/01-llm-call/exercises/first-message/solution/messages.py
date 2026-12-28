def build_messages(history: list[dict], question: str) -> list[dict]:
    return history + [{"role": "user", "content": question}]
