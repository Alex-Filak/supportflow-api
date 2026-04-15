import os


class Settings:
    app_name = "SupportFlow API"
    database_url = os.getenv("DATABASE_URL", "sqlite:///./supportflow.db")
    secret_key = os.getenv("SECRET_KEY", "change-this-secret-for-production")
    algorithm = "HS256"
    access_token_expire_minutes = 60

    @property
    def TELEGRAM_BOT_TOKEN(self) -> str | None:
        return os.getenv("TELEGRAM_BOT_TOKEN")

    @property
    def ENABLE_TELEGRAM_NOTIFICATIONS(self) -> bool:
        value = os.getenv("ENABLE_TELEGRAM_NOTIFICATIONS", "false")
        return value.lower() in {"1", "true", "yes", "on"}


settings = Settings()
