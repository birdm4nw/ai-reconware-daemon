import os
import secrets
import warnings
from pathlib import Path

# Placeholder values that have shipped in this repo's docs and compose file.
# A JWT signed with any of these can be forged by anyone who reads the repo.
KNOWN_INSECURE_SECRET_KEYS = {
    "dev-secret-change-me",
    "change-me-in-production",
    "changeme",
    "secret",
}
MIN_SECRET_KEY_LENGTH = 32


class InsecureConfigError(RuntimeError):
    """Raised at startup when the app would run with a forgeable signing key."""


def resolve_secret_key(env: str, value: str | None) -> str:
    """Return the JWT signing key for this environment, or refuse to start.

    - production: SECRET_KEY must be set, not a known placeholder, and at
      least 32 characters. Otherwise raise, so the container fails to boot
      instead of silently accepting forged tokens.
    - development: if unset, generate a random per-process key and warn
      (tokens stop working after a restart, which is fine locally).
    """
    value = (value or "").strip()
    if env == "production":
        if not value:
            raise InsecureConfigError("SECRET_KEY is not set; refusing to start in production.")
        if value.lower() in KNOWN_INSECURE_SECRET_KEYS:
            raise InsecureConfigError("SECRET_KEY is a known placeholder; refusing to start in production.")
        if len(value) < MIN_SECRET_KEY_LENGTH:
            raise InsecureConfigError(
                f"SECRET_KEY must be at least {MIN_SECRET_KEY_LENGTH} characters in production."
            )
        return value
    if not value or value.lower() in KNOWN_INSECURE_SECRET_KEYS:
        warnings.warn(
            "SECRET_KEY not set (or a placeholder); using a random key for this process. "
            "Set SECRET_KEY in .env to keep sessions across restarts.",
            stacklevel=2,
        )
        return secrets.token_urlsafe(48)
    return value


class Config:
    SECRET_KEY = None  # resolved in create_app() via resolve_secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://localhost/reconware_db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", 50)) * 1024 * 1024

    AZURE_STORAGE_CONNECTION_STRING = os.environ.get("AZURE_STORAGE_CONNECTION_STRING", "")
    AZURE_BLOB_CONTAINER = os.environ.get("AZURE_BLOB_CONTAINER", "binaries")

    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")

    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

    MODELS_DIR = os.environ.get(
        "MODELS_DIR",
        str(Path(__file__).parent.parent / "ml" / "models")
    )


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
