import json
from datetime import datetime

from sqlalchemy import select

from ..config import settings
from ..models import Contact, Conversation, Category, Group
from ..services.message_builder import (
    build_category_message,
    build_clarify_message,
    build_optout_confirm,
)
from ..services.queue import enqueue_message
from ..utils.parsing import parse_category_choice, is_opt_out
from ..utils.logger import db_log


def _channels_for_contact(contact):
    if contact.channels_json:
        try:
            channels = json.loads(contact.channels_json)
            if isinstance(channels, list):
                return [c for c in channels if c]
        except json.JSONDecodeError:
            pass
    return settings.default_channels


def _available_channels(contact):
    channels = _channels_for_contact(contact)
    if not contact.phone:
        channels = [c for c in channels if c not in ("sms", "whatsapp")]
    if not contact.email:
        channels = [c for c in channels if c != "email"]
    return channels


def handle_inbound_message(session, phone, text, channel):
    contact = session.execute(
        select(Contact).where(Contact.phone == phone)
    ).scalar_one_or_none()

    if not contact:
        db_log(session, "WARN", "inbound_unknown_contact", {"phone": phone})
        return "unknown_contact"

    if contact.opt_out:
        db_log(session, "INFO", "inbound_opt_out_ignored", {"contact_id": contact.id})
        return "opt_out"

    if is_opt_out(text):
        contact.opt_out = True
        contact.opt_out_reason = "user_request"
        conversations = session.execute(
            select(Conversation)
            .where(Conversation.contact_id == contact.id)
            .where(Conversation.status.in_(["prompt_queued", "awaiting_response", "category_defined", "final_queued"]))
        ).scalars().all()
        for conv in conversations:
            conv.status = "opt_out"

        if conversations:
            group = session.execute(
                select(Group).where(Group.id == conversations[0].group_id)
            ).scalar_one_or_none()
            if group:
                body = build_optout_confirm(channel, contact, group)
                provider = "twilio" if channel in ("sms", "whatsapp") else "smtp"
                enqueue_message(
                    session,
                    conversations[0],
                    contact,
                    group,
                    None,
                    channel,
                    "optout_confirm",
                    body,
                    provider=provider,
                    force=True,
                )

        db_log(session, "INFO", "contact_opt_out", {"contact_id": contact.id})
        return "opt_out"

    conversation = session.execute(
        select(Conversation)
        .where(Conversation.contact_id == contact.id)
        .where(Conversation.status.in_(["prompt_queued", "awaiting_response"]))
        .order_by(Conversation.updated_at.desc())
    ).scalar_one_or_none()

    if not conversation:
        db_log(session, "WARN", "inbound_no_conversation", {"contact_id": contact.id})
        return "no_conversation"

    group = session.execute(
        select(Group).where(Group.id == conversation.group_id)
    ).scalar_one()

    categories = session.execute(
        select(Category)
        .where(Category.group_id == group.id)
        .order_by(Category.option_number.asc())
    ).scalars().all()

    selected = parse_category_choice(text, categories)
    conversation.last_response_at = datetime.utcnow()
    conversation.response_text = text
    conversation.last_channel = channel

    if not selected:
        body = build_clarify_message(channel, contact, group, categories)
        provider = "twilio" if channel in ("sms", "whatsapp") else "smtp"
        enqueue_message(
            session,
            conversation,
            contact,
            group,
            None,
            channel,
            "clarify",
            body,
            provider=provider,
            force=True,
        )
        db_log(session, "INFO", "inbound_needs_clarify", {
            "conversation_id": conversation.id,
            "contact_id": contact.id,
        })
        return "clarify"

    conversation.category_id = selected.id
    conversation.status = "category_defined"

    channels = _available_channels(contact)
    send_channels = [channel]
    if settings.replicate_other_channels:
        send_channels.extend([c for c in channels if c not in send_channels])
    if not settings.replicate_email_after_reply:
        send_channels = [c for c in send_channels if c != "email"]

    for send_channel in send_channels:
        body = build_category_message(send_channel, contact, group, selected)
        enqueue_message(
            session,
            conversation,
            contact,
            group,
            selected,
            send_channel,
            "final",
            body,
            provider="twilio" if send_channel in ("sms", "whatsapp") else "smtp",
        )

    conversation.status = "final_queued"
    db_log(session, "INFO", "category_selected", {
        "conversation_id": conversation.id,
        "category_id": selected.id,
    })
    return "final_queued"
