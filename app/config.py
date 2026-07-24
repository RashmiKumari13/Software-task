import os
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    APP_NAME: str = "Page Pulse"
    APP_ENV: str = Field(default="production")
    DEBUG: bool = Field(default=False)
    PORT: int = Field(default=8000)
    HOST: str = Field(default="0.0.0.0")

    # Cache Settings
    CACHE_TTL_SECONDS: int = Field(default=300, description="Cache window in seconds (default: 5 mins)")
    CACHE_MAX_ITEMS: int = Field(default=1000)

    # Rate Limiting Settings
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60)
    RATE_LIMIT_MAX_REQUESTS: int = Field(default=30, description="Max requests per IP per window")

    # Audit Engine Settings
    REQUEST_TIMEOUT_SECONDS: float = Field(default=8.0, description="External request timeout in seconds")
    MAX_CONCURRENT_AUDITS: int = Field(default=10, description="Max concurrent external HTTP requests")
    MAX_RESPONSE_BODY_BYTES: int = Field(default=5_000_000, description="Max response size to parse (5MB)")

    # Security
    ALLOW_PRIVATE_IPS: bool = Field(default=False, description="SSRF protection toggle (set True for testing internal mock IPs)")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
