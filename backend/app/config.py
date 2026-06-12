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
    web_source_max_results: int = 6
    web_source_timeout_seconds: int = 13
    # Only return web results from these ecommerce domains (comma-separated), so
    # the web source yields real products, not gift-guide articles. Amazon is
    # excluded by default because it serves scrapers a bot-check page with no
    # product image; the retailers here expose a real og:image we can show.
    web_source_domains: str = "etsy.com,ebay.com,walmart.com,target.com,ikea.com"

    @property
    def web_domains_list(self) -> list[str]:
        return [d.strip() for d in self.web_source_domains.split(",") if d.strip()]

    rate_limit_anon: str = "10/minute"
    rate_limit_auth: str = "60/minute"
    rate_limit_default: str = "120/minute"

    # Comma-separated list of allowed CORS origins, or "*" for any.
    cors_allow_origins: str = "*"

    @property
    def cors_origins_list(self) -> list[str]:
        value = self.cors_allow_origins.strip()
        if value == "*":
            return ["*"]
        return [o.strip() for o in value.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
