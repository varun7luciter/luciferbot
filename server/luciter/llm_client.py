from typing import Dict, List

import requests


class GroqLLMClient:
    api_url = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str, timeout_seconds: int = 25):
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.4,
        max_tokens: int = 1024,
    ) -> str:
        if not self.api_key:
            raise RuntimeError("Missing GROQ_API_KEY. Please configure the backend.")

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(
                self.api_url,
                json=payload,
                headers=headers,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError("Unable to reach the LLM provider right now.") from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError("The LLM provider returned an unreadable response.") from exc

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("The LLM provider returned an empty response.")

        content = choices[0].get("message", {}).get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("The LLM provider returned an invalid response payload.")
        return content.strip()
