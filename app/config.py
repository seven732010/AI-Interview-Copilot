"""Application settings."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AI Interview Copilot"
    app_version: str = "0.1.0"
    host: str = "0.0.0.0"
    port: int = 9910
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_model: str = "gpt-4o-mini"
    demo_mode: bool = True
    embedding_model: str = "text-embedding-3-small"
    data_dir: str = "./data"
    db_path: str = "./data/interview_copilot.db"
    vector_dir: str = "./data/vectorstores"
    knowledge_collection: str = "recruitment_knowledge"
    chunk_size: int = 700
    chunk_overlap: int = 120

    def ensure_directories(self) -> None:
        """Create runtime directories if they do not exist."""

        Path(self.data_dir).mkdir(parents=True, exist_ok=True)
        Path(self.vector_dir).mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
