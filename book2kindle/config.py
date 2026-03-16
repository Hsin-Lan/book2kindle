"""Config management: load and save credentials from ~/.config/book2kindle/.env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values, set_key

CONFIG_DIR = Path.home() / ".config" / "book2kindle"
CONFIG_FILE = CONFIG_DIR / ".env"

REQUIRED_KEYS = [
    "ZLIB_URL",
    "ZLIB_EMAIL",
    "ZLIB_PASSWORD",
    "EMAIL_163",
    "EMAIL_163_AUTH_CODE",
    "KINDLE_EMAIL",
]

KEY_PROMPTS = {
    "ZLIB_URL": "Z-Library mirror URL",
    "ZLIB_EMAIL": "Z-Library email",
    "ZLIB_PASSWORD": "Z-Library password",
    "EMAIL_163": "163 sender email",
    "EMAIL_163_AUTH_CODE": "163 SMTP auth code (NOT login password)",
    "KINDLE_EMAIL": "Kindle email address",
}


def load() -> dict[str, str]:
    """Load config from file, falling back to environment variables."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    values: dict[str, str] = {}
    if CONFIG_FILE.exists():
        values.update({k: v for k, v in dotenv_values(CONFIG_FILE).items() if v is not None})
    # env vars override file values
    for key in REQUIRED_KEYS:
        env_val = os.environ.get(key)
        if env_val:
            values[key] = env_val
    return values


def save(key: str, value: str) -> None:
    """Persist a single key=value to the config file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.touch(mode=0o600, exist_ok=True)
    set_key(str(CONFIG_FILE), key, value, quote_mode="never")


def missing_keys(cfg: dict[str, str]) -> list[str]:
    """Return list of required keys not present in cfg."""
    return [k for k in REQUIRED_KEYS if not cfg.get(k)]
