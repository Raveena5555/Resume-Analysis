from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    DATABASE_URL: str
    JWT_SECRET: str
    JWT_EXPIRE_MINUTES: int
    MAX_UPLOAD_MB: int
    UPLOAD_DIR: Path = BASE_DIR / "uploads"

    EMBEDDING_MODEL: str
    EMBEDDING_DIM: int

    ANTHROPIC_API_KEY: str = ""
    LLM_MODEL: str


settings = Settings()
