from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database - porta 5433 per Visual DVR
    database_url: str = "postgresql://dvr_user:dvr_local_dev_2024@localhost:5433/visual_dvr"

    # CORS - porta 5174 per Visual DVR frontend
    cors_origins: str = "http://localhost:5174"

    # File uploads
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 50

    # API
    api_prefix: str = "/api/v1"

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
