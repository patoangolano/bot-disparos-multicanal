import argparse
import json

from sqlalchemy import select

from app.config import settings
from app.db import init_db, get_session
from app.models import Contact, ContactGroup, Group, Category, Conversation
from app.services.message_builder import build_prompt_message
from app.services.queue import enqueue_message


def _channels_for_contact(contact):
    if contact.channels_json:
        try:
            channels = json.loads(contact.channels_json)
            if isinstance(channels, list):
                return [c for c in channels if c]
        except json.JSONDecodeError:
            pass
    return settings.default_channels


def main():
    parser = argparse.ArgumentParser(description="Start campaign and send prompt messages")
    parser.add_argument("--group-id", required=True)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--email-prompt", action="store_true")
    args = parser.parse_args()

    init_db()
    session = get_session()
    queued = 0
    skipped = 0

    try:
        group = session.execute(
            select(Group).where(Group.id == args.group_id)
        ).scalar_one()

        categories = session.execute(
            select(Category)
            .where(Category.group_id == group.id)
            .order_by(Category.option_number.asc())
        ).scalars().all()

        contacts = session.execute(
            select(Contact)
            .join(ContactGroup, ContactGroup.contact_id == Contact.id)
            .where(ContactGroup.group_id == group.id)
        ).scalars().all()

        for contact in contacts:
            if contact.opt_out:
                skipped += 1
                continue

            channels = _channels_for_contact(contact)
            interactive = [c for c in channels if c in ("sms", "whatsapp")]
            if (settings.allow_email_prompt or args.email_prompt) and "email" in channels:
                interactive.append("email")
            if not interactive:
                skipped += 1
                continue

            conversation = session.execute(
                select(Conversation)
                .where(Conversation.contact_id == contact.id)
                .where(Conversation.group_id == group.id)
            ).scalar_one_or_none()

            if conversation and not args.force:
                skipped += 1
                continue

            if not conversation:
                conversation = Conversation(contact_id=contact.id, group_id=group.id, status="prompt_queued")
                session.add(conversation)
                session.flush()
            else:
                conversation.status = "prompt_queued"
                conversation.category_id = None
                conversation.response_text = None
                conversation.last_response_at = None

            for channel in interactive:
                if channel in ("sms", "whatsapp") and not contact.phone:
                    continue
                if channel == "email" and not contact.email:
                    continue
                body = build_prompt_message(channel, contact, group, categories)
                provider = "twilio" if channel in ("sms", "whatsapp") else "smtp"
                enqueue_message(
                    session,
                    conversation,
                    contact,
                    group,
                    None,
                    channel,
                    "prompt",
                    body,
                    provider=provider,
                    force=args.force,
                )
                queued += 1

        session.commit()
        print("queued:", queued)
        print("skipped:", skipped)
    finally:
        session.close()


if __name__ == "__main__":
    main()
