from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _resolve_sqlite_url(url: str) -> str:
    """Make relative SQLite paths independent of the current working directory.

    `sqlite+aiosqlite:///./marketplace.db` used to create a different database
    depending on where uvicorn was started. Relative SQLite paths now always
    resolve against the `backend/` directory, so the app, Alembic and tests all
    see the same file. PostgreSQL URLs are returned unchanged.
    """
    if not url.startswith("sqlite+") or ":///" not in url:
        return url

    scheme, path = url.split(":///", 1)
    if not path or path == ":memory:" or path.startswith("file:"):
        return url

    candidate = Path(path)
    if candidate.is_absolute():
        return url

    resolved = (BACKEND_DIR / candidate).resolve()
    return f"{scheme}:///{resolved.as_posix()}"


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    cors_origins: str = "http://localhost:5173"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    sync_api_key: str = ""
    onec_base_url: str = ""
    onec_username: str = ""
    onec_password: str = ""
    onec_products_path: str = "/odata/standard.odata/Catalog_Номенклатура"
    onec_orders_path: str = "/hs/marketplace/orders"
    paytest_base_url: str = "http://127.0.0.1:8100"
    paytest_api_key: str = "paytest-dev-key"
    paytest_callback_url: str = "http://127.0.0.1:8000/api/v1/payments/webhook"
    paytest_timeout_seconds: float = 10.0
    frontend_base_url: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        extra="ignore",
    )

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        return _resolve_sqlite_url(value)


settings = Settings()
