import os
from abc import ABC, abstractmethod
import requests


class LLMProvider(ABC):
    @abstractmethod
    def chat(self, messages: list) -> str:
        pass


class MockProvider(LLMProvider):
    def __init__(self):
        self._round = 0
        self._responses = {}

    def set_response(self, response: str, at_round: int = None):
        if at_round is None:
            at_round = self._round
        self._responses[at_round] = response

    def chat(self, messages: list) -> str:
        self._round += 1
        return self._responses.get(self._round, f"mock reply at round {self._round}")


class DeepSeekProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com/v1"):
        if not api_key:
            raise ValueError("API key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def chat(self, messages: list, model: str = "deepseek-chat") -> str:
        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={"model": model, "messages": messages},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
