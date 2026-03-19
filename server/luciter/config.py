import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _load_env() -> None:
    package_dir = Path(__file__).resolve().parent
    server_dir = package_dir.parent
    root_dir = server_dir.parent
    server_env = server_dir / ".env"
    root_env = root_dir / ".env"
    if server_env.exists():
        load_dotenv(server_env)
    if root_env.exists():
        load_dotenv(root_env)


def _to_bool(raw: str, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str
    groq_timeout_seconds: int
    image_api_url: str
    image_api_key: str
    chat_history_window: int
    intent_llm_enabled: bool


def load_settings() -> Settings:
    _load_env()
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
        groq_timeout_seconds=int(os.getenv("GROQ_TIMEOUT_SECONDS", "25")),
        image_api_url=os.getenv("IMAGE_API_URL", "").strip(),
        image_api_key=os.getenv("IMAGE_API_KEY", "").strip(),
        chat_history_window=max(4, int(os.getenv("CHAT_HISTORY_WINDOW", "12"))),
        intent_llm_enabled=_to_bool(os.getenv("INTENT_LLM_ENABLED"), default=True),
    )
