from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PAYTEST_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Configuration of the standalone payment simulator.

    Environment variables: PAYTEST_API_KEY, PAYTEST_PUBLIC_BASE_URL,
    PAYTEST_DATABASE_PATH, PAYTEST_CALLBACK_TIMEOUT_SECONDS.
    For local development the shared project `.env` is read as well.
    """

    paytest_api_key: str = "paytest-dev-key"
    paytest_public_base_url: str = "http://localhost:8100"
    paytest_database_path: str = str(PAYTEST_DIR / "paytest.db")
    paytest_callback_timeout_seconds: float = 10.0

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        extra="ignore",
    )
