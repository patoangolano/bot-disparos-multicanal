import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import make_msgid


@dataclass
class SmtpConfig:
    host: str
    port: int
    user: str
    password: str
    from_addr: str
    use_tls: bool


def _send_with_config(config, to_email, subject, body):
    if not config.host:
        raise ValueError("SMTP host not configured")

    message_id = make_msgid()
    msg = EmailMessage()
    msg["From"] = config.from_addr or config.user
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["Message-ID"] = message_id
    msg.set_content(body)

    server = smtplib.SMTP(config.host, config.port, timeout=20)
    try:
        if config.use_tls:
            server.starttls()
        if config.user:
            server.login(config.user, config.password)
        server.send_message(msg)
    finally:
        server.quit()

    return message_id


def send_email(primary, fallback, to_email, subject, body):
    last_error = None
    for config in [primary, fallback]:
        if not config or not config.host:
            continue
        try:
            return _send_with_config(config, to_email, subject, body)
        except Exception as exc:
            last_error = exc
            continue

    if last_error:
        raise last_error
    raise ValueError("No SMTP configuration available")
