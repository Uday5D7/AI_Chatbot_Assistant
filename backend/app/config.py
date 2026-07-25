"""
Centralized application configuration loaded from environment variables.
Uses pydantic-settings so values are validated at startup and fail fast
if something required is missing/misconfigured.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Chatbot Assistant"
    environment: str = "development"

    secret_key: str = "insecure-dev-key-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "ai_chatbot"

    frontend_origin: str = "http://localhost:5173"

    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""

    rate_limit_per_minute: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
