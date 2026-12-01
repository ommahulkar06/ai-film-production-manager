import os
from typing import List, Union, Any
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    PROJECT_NAME: str = "AI-Based Film Production Manager"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # Environment & Mock Fallback
    ENVIRONMENT: str = "development"
    DEMO_MODE: bool = False  # Deterministic full responses when true or when keys missing

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./film_production.db"
    # LangGraph checkpoints (defaults to a sibling of the app database)
    LANGGRAPH_CHECKPOINT_DB: str = ""

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

    # AI Provider Settings
    LLM_PROVIDER: str = "gemini"
    LLM_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = "gemini-2.5-flash"

    # Fine-Tuned Model Endpoint
    FINETUNED_MODEL_ENABLED: bool = False
    FINETUNED_MODEL_NAME: str = "film-screenplay-lora-v1"
    FINETUNED_MODEL_BASE_URL: str = ""
    FINETUNED_MODEL_API_KEY: str = ""

    # Embedding Provider
    EMBEDDING_PROVIDER: str = "openai"
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Image Generation Provider
    IMAGE_PROVIDER: str = "mock"
    IMAGE_API_KEY: str = ""
    IMAGE_MODEL: str = "dall-e-3"

    # Speech To Text Provider
    SPEECH_PROVIDER: str = "mock"
    SPEECH_API_KEY: str = ""
    SPEECH_MODEL: str = "whisper-1"

    # Translation Provider
    TRANSLATION_PROVIDER: str = "mock"
    TRANSLATION_API_KEY: str = ""

    # Supported Languages
    SUPPORTED_LANGUAGES: List[str] = ["en", "hi", "mr"]
    DEFAULT_CURRENCY: str = "INR"
    DEFAULT_CURRENCY_SYMBOL: str = "₹"

    # File Storage
    STORAGE_PATH: str = "./storage"
    UPLOAD_MAX_BYTES: int = 25 * 1024 * 1024  # 25 MB

    def model_post_init(self, __context: Any) -> None:
        if not self.LLM_API_KEY and self.GEMINI_API_KEY:
            self.LLM_API_KEY = self.GEMINI_API_KEY
        elif self.LLM_API_KEY and not self.GEMINI_API_KEY:
            self.GEMINI_API_KEY = self.LLM_API_KEY


settings = Settings()
