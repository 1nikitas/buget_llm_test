from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    OPENROUTER_API_KEY: str
    AGENT_MODEL: str = "openai/gpt-4o-mini"  # Default model format for OpenRouter
    OPENROUTER_API_BASE: str = "https://openrouter.ai/api/v1"
    ROUTER_TEMPERATURE: float = 0.0
    BUDGET_TEMPERATURE: float = 0.2
    SMALLTALK_TEMPERATURE: float = 0.7
    MAX_HISTORY: int = 10
    LOG_LEVEL: str = "INFO"
    ENABLE_LANGFUSE: bool = False
    LANGFUSE_HOST: Optional[str] = (
        None  # Langfuse API URL (e.g., https://cloud.langfuse.com)
    )
    LANGFUSE_PUBLIC_KEY: Optional[str] = None  # Langfuse public API key
    LANGFUSE_SECRET_KEY: Optional[str] = None  # Langfuse secret API key
    LANGFUSE_DEBUG: bool = False  # Enable Langfuse debugging

    model_config = {"env_file": ".env"}


settings = Settings()
