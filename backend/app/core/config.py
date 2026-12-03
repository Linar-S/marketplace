from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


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

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent.parent.parent.parent / ".env"),
        extra="ignore",
    )


settings = Settings()
