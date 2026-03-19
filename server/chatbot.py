"""
Backward-compatible chatbot helpers.

The main assistant flow now lives in `luciter.assistant.LuciterAssistant`.
This file keeps a lightweight helper so older imports do not break.
"""

from luciter.config import load_settings
from luciter.llm_client import GroqLLMClient


def chat_with_groq(message: str) -> str:
    settings = load_settings()
    llm = GroqLLMClient(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        timeout_seconds=settings.groq_timeout_seconds,
    )
    system_prompt = (
        "You are Luciter, a helpful AI assistant. Keep responses clear, friendly, and concise."
    )
    return llm.chat(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": (message or "").strip()},
        ],
        temperature=0.5,
        max_tokens=900,
    )
