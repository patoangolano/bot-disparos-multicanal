import time
from datetime import datetime, timedelta

from sqlalchemy import select, func

from ..models import Delivery, Message


def enforce_rate_limit(session, channel, rate_per_minute):
    if not rate_per_minute or rate_per_minute <= 0:
        return

    window_start = datetime.utcnow() - timedelta(seconds=60)

    count = session.execute(
        select(func.count(Delivery.id))
        .join(Message, Delivery.message_id == Message.id)
        .where(Delivery.status == "sent")
        .where(Delivery.sent_at >= window_start)
        .where(Message.channel == channel)
    ).scalar_one()

    if count < rate_per_minute:
        return

    earliest = session.execute(
        select(Delivery.sent_at)
        .join(Message, Delivery.message_id == Message.id)
        .where(Delivery.status == "sent")
        .where(Delivery.sent_at >= window_start)
        .where(Message.channel == channel)
        .order_by(Delivery.sent_at.asc())
        .limit(1)
    ).scalar_one_or_none()

    if earliest is None:
        return

    wait_seconds = max(0.0, 60.0 - (datetime.utcnow() - earliest).total_seconds())
    if wait_seconds > 0:
        time.sleep(wait_seconds)
