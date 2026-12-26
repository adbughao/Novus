from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Novus API"
    database_url: str = "postgresql+asyncpg://app:change_me@db:5432/novus"
    valkey_url: str = "redis://redis:6379/0"
    jwt_secret: str = "change_me_to_a_long_random_secret"
    secure_cookies: bool = False

    github_token: str | None = None
    core_api_key: str | None = None
    reddit_client_id: str | None = None
    reddit_secret: str | None = None
    reddit_user_agent: str = "Novus/0.1"
    crawler_contact: str = ""

    feature_reddit: bool = False
    feature_campus_tab: bool = True
    feature_appstore: bool = False
    feature_playstore: bool = False
    require_school_email: bool = False
    public_base_url: str = "http://localhost"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    match_threshold: float = 0.55
    enable_local_embeddings: bool = False
    ollama_enabled: bool = False
    ollama_url: str = "http://host.docker.internal:11434"
    openai_compatible_providers: dict[str, str] = Field(default_factory=dict)
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = ""


settings = Settings()
