import os
import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    bot_token: str
    webhook_base_url: str
    webhook_secret: str
    port: int
    app_version: str

    @property
    def webhook_path(self) -> str:
        return f"/webhook/{self.webhook_secret}"

    @property
    def webhook_url(self) -> str:
        return self.webhook_base_url.rstrip("/") + self.webhook_path


def load() -> Settings:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is required. Set it before starting the bot."
        )

    base_url = os.environ.get("TELEGRAM_WEBHOOK_BASE_URL", "").strip()
    if not base_url:
        raise RuntimeError(
            "TELEGRAM_WEBHOOK_BASE_URL is required (public HTTPS URL where this "
            "service is reachable). Set it before starting the bot."
        )

    secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "").strip() or uuid.uuid4().hex
    port = int(os.environ.get("PORT", "8080"))
    app_version = os.environ.get("APP_VERSION", "dev")

    return Settings(
        bot_token=token,
        webhook_base_url=base_url,
        webhook_secret=secret,
        port=port,
        app_version=app_version,
    )


PUBLIC_ENV_KEYS = ("PORT", "APP_VERSION", "TELEGRAM_WEBHOOK_BASE_URL")


def public_env_echo(settings: Settings) -> dict[str, str]:
    return {
        "PORT": str(settings.port),
        "APP_VERSION": settings.app_version,
        "TELEGRAM_WEBHOOK_BASE_URL": settings.webhook_base_url,
        "TELEGRAM_WEBHOOK_PATH": settings.webhook_path,
    }
