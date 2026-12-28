import httpx


class TruncatedReply(Exception):
    """The model hit a token limit before finishing."""


class Conversation:
    def __init__(
        self,
        client: httpx.Client,
        model: str,
        system: str | None = None,
        max_tokens: int = 300,
        temperature: float = 0.2,
    ):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.messages = [{"role": "system", "content": system}] if system else []
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0}

    def send(self, text: str) -> str:
        response = self.client.post(
            "chat/completions",
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": text}],
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
