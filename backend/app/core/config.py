from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "NetOps Lite AI"
    app_env: str = "development"
    app_debug: bool = False
    api_prefix: str = "/api"
    log_level: str = "INFO"

    # Security & JWT
    jwt_secret_key: str = Field(
        default="dev-only-change-me-in-production-32-chars-minimum-secret"
    )
    jwt_refresh_secret_key: str = Field(
        default="dev-only-refresh-change-me-in-production-32-chars-min"
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"
    rate_limit_requests_per_minute: int = 120

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "netops_lite_ai"

    # ChromaDB
    chroma_mode: str = "persistent"  # persistent | http | ephemeral
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "netops_knowledge_base"

    # Uploads
    upload_dir: str = "./uploads"
    max_log_upload_mb: int = 10
    max_doc_upload_mb: int = 15
    max_attachment_upload_mb: int = 10

    # Embeddings
    embedding_provider: str = "sentence_transformers"  # sentence_transformers | hash_fallback
    embedding_model_name: str = "all-MiniLM-L6-v2"

    # LLM Provider
    llm_provider: str = "heuristic"  # openai | gemini | anthropic | ollama | heuristic
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 1500
    llm_timeout_seconds: int = 30
    openai_api_key: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # Redaction
    redact_sensitive_data: bool = True
    custom_redaction_patterns: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def custom_redaction_list(self) -> List[str]:
        return [p.strip() for p in self.custom_redaction_patterns.split("||") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
