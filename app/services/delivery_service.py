from ..config import settings
from .providers.email_smtp import SmtpConfig, send_email
from .providers.twilio_sms import send_sms
from .providers.twilio_whatsapp import send_whatsapp


def _smtp_configs():
    primary = SmtpConfig(
        host=settings.smtp_host,
        port=settings.smtp_port,
        user=settings.smtp_user,
        password=settings.smtp_pass,
        from_addr=settings.smtp_from,
        use_tls=settings.smtp_use_tls,
    )
    fallback = None
    if settings.smtp_fallback_host:
        fallback = SmtpConfig(
            host=settings.smtp_fallback_host,
            port=settings.smtp_fallback_port,
            user=settings.smtp_fallback_user,
            password=settings.smtp_fallback_pass,
            from_addr=settings.smtp_fallback_from,
            use_tls=settings.smtp_fallback_use_tls,
        )
    return primary, fallback


def _email_subject(group, category, kind):
    base = group.name or "Campanha"
    if kind == "prompt":
        return f"{base} - Categoria"
    if category:
        return f"{base} - {category.name}"
    return base


def send_via_channel(channel, contact, group, category, kind, body):
    if channel == "sms":
        sid = send_sms(
            settings.twilio_account_sid,
            settings.twilio_auth_token,
            settings.twilio_sms_from,
            contact.phone,
            body,
        )
        return "twilio", sid

    if channel == "whatsapp":
        sid = send_whatsapp(
            settings.twilio_account_sid,
            settings.twilio_auth_token,
            settings.twilio_whatsapp_from,
            contact.phone,
            body,
        )
        return "twilio", sid

    if channel == "email":
        if not contact.email:
            raise ValueError("Contact email missing")
        primary, fallback = _smtp_configs()
        subject = _email_subject(group, category, kind)
        message_id = send_email(primary, fallback, contact.email, subject, body)
        return "smtp", message_id

    raise ValueError(f"Unsupported channel: {channel}")
