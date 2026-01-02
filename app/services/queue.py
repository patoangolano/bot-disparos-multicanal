from datetime import datetime

from sqlalchemy import select

from ..models import Message, Delivery
from ..utils.logger import db_log


def enqueue_message(
    session,
    conversation,
    contact,
    group,
    category,
    channel,
    kind,
    body,
    provider,
    force=False,
):
    dedupe_key = f"{conversation.id}:{channel}:{kind}"
    message = session.execute(
        select(Message).where(Message.dedupe_key == dedupe_key)
    ).scalar_one_or_none()

    if message:
        if force:
            message.body = body
            delivery = session.execute(
                select(Delivery).where(Delivery.message_id == message.id)
            ).scalar_one_or_none()
            if delivery:
                delivery.status = "pending"
                delivery.attempts = 0
                delivery.last_error = None
                delivery.next_attempt_at = None
            db_log(session, "INFO", "message_requeued", {
                "message_id": message.id,
                "channel": channel,
                "kind": kind,
            })
        return message

    message = Message(
        conversation_id=conversation.id,
        contact_id=contact.id,
        group_id=group.id,
        category_id=category.id if category else None,
        channel=channel,
        kind=kind,
        body=body,
        dedupe_key=dedupe_key,
    )
    session.add(message)
    session.flush()

    delivery = Delivery(
        message_id=message.id,
        status="pending",
        provider=provider,
    )
    session.add(delivery)

    db_log(session, "INFO", "message_queued", {
        "message_id": message.id,
        "channel": channel,
        "kind": kind,
    })

    return message
