import argparse

from sqlalchemy import select

from app.db import init_db, get_session
from app.models import Delivery, Message


def main():
    parser = argparse.ArgumentParser(description="Reprocess failed deliveries")
    parser.add_argument("--group-id", default="")
    args = parser.parse_args()

    init_db()
    session = get_session()
    try:
        query = (
            select(Delivery)
            .join(Message, Delivery.message_id == Message.id)
            .where(Delivery.status == "failed")
        )
        if args.group_id:
            query = query.where(Message.group_id == args.group_id)

        deliveries = session.execute(query).scalars().all()
        for delivery in deliveries:
            delivery.status = "pending"
            delivery.attempts = 0
            delivery.last_error = None
            delivery.next_attempt_at = None

        session.commit()
        print("requeued:", len(deliveries))
    finally:
        session.close()


if __name__ == "__main__":
    main()
