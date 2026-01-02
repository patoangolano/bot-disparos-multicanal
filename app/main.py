from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import PlainTextResponse
from twilio.request_validator import RequestValidator

from .config import settings
from .db import init_db, get_session
from .services.inbound_service import handle_inbound_message
from .utils.logger import get_logger

logger = get_logger("api")

app = FastAPI(title="bot-disparos-multicanal")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/webhooks/twilio")
async def twilio_webhook(
    request: Request,
    From: str = Form(...),
    Body: str = Form(...),
    MessageSid: str = Form(None),
):
    if settings.twilio_validate_webhook:
        signature = request.headers.get("X-Twilio-Signature", "")
        validator = RequestValidator(settings.twilio_auth_token)
        form = await request.form()
        url = settings.public_base_url.rstrip("/") + request.url.path
        if not validator.validate(url, dict(form), signature):
            raise HTTPException(status_code=403, detail="Invalid signature")

    channel = "whatsapp" if From.startswith("whatsapp:") else "sms"
    phone = From.replace("whatsapp:", "")

    session = get_session()
    try:
        result = handle_inbound_message(session, phone, Body, channel)
        session.commit()
        return PlainTextResponse(result)
    except Exception as exc:
        session.rollback()
        logger.exception("webhook_error")
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        session.close()
