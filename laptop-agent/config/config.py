"""Loads and validates application configuration from environment variables / .env."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ConfigError(Exception):
    """Raised when required configuration is missing or invalid. Fatal - not retried."""


@dataclass(frozen=True)
class AppConfig:
    firebase_credentials_path: str
    device_id: str
    poll_interval_seconds: int
    log_level: str


def load_config() -> AppConfig:
    # Look for .env next to this file (laptop-agent/config/.env), regardless of cwd.
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    load_dotenv(dotenv_path=env_path)

    device_id = os.getenv("DEVICE_ID", "").strip()
    if not device_id:
        raise ConfigError(
            "DEVICE_ID is not set. Copy config/.env.example to config/.env and set DEVICE_ID."
        )

    credentials_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "config/serviceAccountKey.json").strip()
    if not os.path.isfile(credentials_path):
        raise ConfigError(
            f"Firebase credentials file not found at '{credentials_path}'. "
            "Download a service account key from the Firebase console and set "
            "FIREBASE_CREDENTIALS_PATH in config/.env."
        )

    try:
        poll_interval_seconds = int(os.getenv("POLL_INTERVAL_SECONDS", "5"))
    except ValueError as exc:
        raise ConfigError("POLL_INTERVAL_SECONDS must be an integer.") from exc

    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()

    return AppConfig(
        firebase_credentials_path=credentials_path,
        device_id=device_id,
        poll_interval_seconds=poll_interval_seconds,
        log_level=log_level,
    )
