"""Configuration settings for the Flask web application."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    aws_region: str = "eu-central-1"
    s3_bucket_name: str = "bewerbungs-sorter-dev"
    dynamodb_table_name: str = "bewerbungs-sorter-candidates"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    max_upload_mb: int = 15
    presigned_url_ttl_seconds: int = 300
    score_top_threshold: int = 80
    score_review_threshold: int = 50

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()