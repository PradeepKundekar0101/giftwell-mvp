from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///:memory:"
    jwt_secret: str = "test-secret"
    jwt_expiry_minutes: int = 10080
    jwt_algorithm: str = "HS256"

    openai_api_key: str = "test-openai-key"
    openai_model: str = "gpt-4o-mini"

    firecrawl_api_key: str = "test-firecrawl-key"
    web_source_max_results: int = 8
    web_source_timeout_seconds: int = 20

    rate_limit_anon: str = "10/minute"
    rate_limit_auth: str = "60/minute"
    rate_limit_default: str = "120/minute"


@lru_cache
def get_settings() -> Settings:
    return Settings()
