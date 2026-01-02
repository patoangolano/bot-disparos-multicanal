from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _bool_env(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "y", "on")


def _int_env(name, default):
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def _float_env(name, default):
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return float(value)


@dataclass
class Settings:
    project_root: Path
    templates_dir: Path
    database_url: str
    log_level: str
    rate_limit_per_minute: int
    max_retries: int
    retry_backoff_seconds: int
    worker_poll_seconds: float
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_pass: str
    smtp_from: str
    smtp_use_tls: bool
    smtp_fallback_host: str
    smtp_fallback_port: int
    smtp_fallback_user: str
    smtp_fallback_pass: str
    smtp_fallback_from: str
    smtp_fallback_use_tls: bool
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_sms_from: str
    twilio_whatsapp_from: str
    twilio_validate_webhook: bool
    public_base_url: str
    allow_email_prompt: bool
    replicate_email_after_reply: bool
    replicate_other_channels: bool
    default_channels: list


def load_settings():
    load_dotenv(PROJECT_ROOT / ".env")

    default_channels_raw = os.getenv("DEFAULT_CHANNELS", "sms,whatsapp,email")
    default_channels = [c.strip() for c in default_channels_raw.split(",") if c.strip()]

    return Settings(
        project_root=PROJECT_ROOT,
        templates_dir=PROJECT_ROOT / "templates",
        database_url=os.getenv("DATABASE_URL", "sqlite:///data/bot.db"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        rate_limit_per_minute=_int_env("RATE_LIMIT_PER_MINUTE", 30),
        max_retries=_int_env("MAX_RETRIES", 3),
        retry_backoff_seconds=_int_env("RETRY_BACKOFF_SECONDS", 10),
        worker_poll_seconds=_float_env("WORKER_POLL_SECONDS", 1.5),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=_int_env("SMTP_PORT", 587),
        smtp_user=os.getenv("SMTP_USER", ""),
        smtp_pass=os.getenv("SMTP_PASS", ""),
        smtp_from=os.getenv("SMTP_FROM", ""),
        smtp_use_tls=_bool_env("SMTP_USE_TLS", True),
        smtp_fallback_host=os.getenv("SMTP_FALLBACK_HOST", ""),
        smtp_fallback_port=_int_env("SMTP_FALLBACK_PORT", 587),
        smtp_fallback_user=os.getenv("SMTP_FALLBACK_USER", ""),
        smtp_fallback_pass=os.getenv("SMTP_FALLBACK_PASS", ""),
        smtp_fallback_from=os.getenv("SMTP_FALLBACK_FROM", ""),
        smtp_fallback_use_tls=_bool_env("SMTP_FALLBACK_USE_TLS", True),
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
        twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
        twilio_sms_from=os.getenv("TWILIO_SMS_FROM", ""),
        twilio_whatsapp_from=os.getenv("TWILIO_WHATSAPP_FROM", ""),
        twilio_validate_webhook=_bool_env("TWILIO_VALIDATE_WEBHOOK", True),
        public_base_url=os.getenv("PUBLIC_BASE_URL", "http://localhost:8000"),
        allow_email_prompt=_bool_env("ALLOW_EMAIL_PROMPT", False),
        replicate_email_after_reply=_bool_env("REPLICATE_EMAIL_AFTER_REPLY", True),
        replicate_other_channels=_bool_env("REPLICATE_OTHER_CHANNELS", True),
        default_channels=default_channels,
    )


settings = load_settings()
