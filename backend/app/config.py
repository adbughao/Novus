from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Novus API"
    database_url: str = "postgresql+asyncpg://app:change_me@db:5432/novus"
    valkey_url: str = "redis://redis:6379/0"
    jwt_secret: str = "change_me_to_a_long_random_secret"

    github_token: str | None = None
    core_api_key: str | None = None
    reddit_client_id: str | None = None
    reddit_secret: str | None = None

    feature_reddit: bool = False
    feature_campus_tab: bool = True
    require_school_email: bool = False
    match_threshold: float = 0.55


settings = Settings()
