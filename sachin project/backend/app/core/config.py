from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HR Analytics Employee Performance and Diversity Dashboard"
    environment: str = "development"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'hr_analytics_local.db').as_posix()}"
    jwt_secret_key: str = "local-dev-secret-change-in-production-32chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080
    encryption_key: str = ""
    storage_backend: str = "local"
    local_storage_dir: str = str(BACKEND_DIR / "storage")
    s3_bucket: str = ""
    s3_endpoint_url: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    min_evaluation_days: int = 5
    diversity_min_group_size: int = 5
    rate_limit_per_minute: int = 180
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"

    @property
    def resolved_database_url(self) -> str:
        if self.database_url.startswith("sqlite:///./"):
            rel = self.database_url[len("sqlite:///./"):]
            return f"sqlite:///{(BACKEND_DIR / rel).as_posix()}"
        return self.database_url

    @property
    def resolved_storage_dir(self) -> Path:
        p = Path(self.local_storage_dir)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
