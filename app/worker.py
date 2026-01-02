import time
from datetime import datetime, timedelta

from sqlalchemy import select, or_, func

from .config import settings
from .db import init_db, get_session
from .models import Delivery, Message, Contact, Group, Category, Conversation
from .services.delivery_service import send_via_channel
from .services.rate_limiter import enforce_rate_limit
from .utils.logger import get_logger, db_log

logger = get_logger("worker")


def _fetch_next_delivery(session):
    now = datetime.utcnow()
    return session.execute(
        select(Delivery)
        .where(Delivery.status.in_(["pending", "retry"]))
        .where(or_(Delivery.next_attempt_at.is_(None), Delivery.next_attempt_at <= now))
        .order_by(Delivery.created_at.asc())
        .limit(1)
    ).scalar_one_or_none()


def _all_final_sent(session, conversation_id):
    total = session.execute(
        select(func.count(Message.id))
        .where(Message.conversation_id == conversation_id)
        .where(Message.kind == "final")
    ).scalar_one()

    if total == 0:
        return False

    sent = session.execute(
        select(func.count(Delivery.id))
        .join(Message, Delivery.message_id == Message.id)
        .where(Message.conversation_id == conversation_id)
        .where(Message.kind == "final")
        .where(Delivery.status == "sent")
    ).scalar_one()

    return sent == total


def _update_conversation_after_send(session, conversation, message):
    if message.kind == "prompt":
        conversation.status = "awaiting_response"
        conversation.last_prompt_at = datetime.utcnow()
        return

    if message.kind == "final":
        if _all_final_sent(session, conversation.id):
            conversation.status = "final_sent"


def run_worker():
    init_db()
    logger.info("worker_started")

    while True:
        current_delivery_id = None
        session = get_session()
        try:
            delivery = _fetch_next_delivery(session)
            if not delivery:
                session.commit()
                time.sleep(settings.worker_poll_seconds)
                continue

            delivery.status = "processing"
            current_delivery_id = delivery.id
            session.commit()

            message = session.execute(
                select(Message).where(Message.id == delivery.message_id)
            ).scalar_one()
            contact = session.execute(
                select(Contact).where(Contact.id == message.contact_id)
            ).scalar_one()
            group = session.execute(
                select(Group).where(Group.id == message.group_id)
            ).scalar_one()
            category = None
            if message.category_id:
                category = session.execute(
                    select(Category).where(Category.id == message.category_id)
                ).scalar_one()
            conversation = session.execute(
                select(Conversation).where(Conversation.id == message.conversation_id)
            ).scalar_one()

            if contact.opt_out:
                delivery.status = "skipped"
                delivery.last_error = "opt_out"
                conversation.status = "opt_out"
                db_log(session, "INFO", "delivery_skipped_opt_out", {
                    "delivery_id": delivery.id,
                    "contact_id": contact.id,
                })
                session.commit()
                continue

            enforce_rate_limit(session, message.channel, settings.rate_limit_per_minute)

            provider, provider_message_id = send_via_channel(
                message.channel,
                contact,
                group,
                category,
                message.kind,
                message.body,
            )

            delivery.status = "sent"
            delivery.provider = provider
            delivery.provider_message_id = str(provider_message_id)
            delivery.sent_at = datetime.utcnow()
            delivery.last_error = None

            _update_conversation_after_send(session, conversation, message)

            db_log(session, "INFO", "delivery_sent", {
                "delivery_id": delivery.id,
                "channel": message.channel,
            })
            session.commit()

        except Exception as exc:
            session.rollback()
            session = get_session()
            delivery = None
            if current_delivery_id:
                delivery = session.execute(
                    select(Delivery).where(Delivery.id == current_delivery_id)
                ).scalar_one_or_none()
            if delivery:
                delivery.attempts += 1
                delivery.last_error = str(exc)
                if delivery.attempts >= settings.max_retries:
                    delivery.status = "failed"
                else:
                    delivery.status = "retry"
                    backoff = settings.retry_backoff_seconds * (2 ** max(delivery.attempts - 1, 0))
                    delivery.next_attempt_at = datetime.utcnow() + timedelta(seconds=backoff)
                db_log(session, "ERROR", "delivery_failed", {
                    "delivery_id": delivery.id,
                    "attempts": delivery.attempts,
                    "error": str(exc),
                })
                session.commit()
            logger.exception("delivery_error")
        finally:
            session.close()


def main():
    run_worker()


if __name__ == "__main__":
    main()
