from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./projectpath.db"
    frontend_origin: str = "http://localhost:5173"
    session_hours: int = Field(default=8, ge=1, le=24)
    cookie_secure: bool = False
    admin_emails: str = ""
    mock_ai: bool = True
    llm_api_key: str = ""
    llm_provider: Literal["gemini", "ollama"] = "gemini"
    llm_model: str = Field(default="", max_length=100)
    ollama_port: int = Field(default=11434, ge=1024, le=65535)
    local_timeout: int = Field(default=120, ge=10, le=180)
    embedding_model: str = Field(default="", max_length=100)
    github_token: str = ""
    prompt_version: str = "ideas-v1"
    token_limit: int = Field(default=6000, ge=500, le=16000)
    provider_timeout: float = Field(default=8, ge=1, le=30)
    provider_retries: int = Field(default=1, ge=0, le=2)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def generation_model(self):
        return f"{self.llm_provider}/{self.llm_model}"

    @property
    def normalized_database_url(self):
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url


@lru_cache
def get_settings():
    return Settings()
