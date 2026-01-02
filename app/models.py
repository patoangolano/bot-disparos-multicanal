import uuid

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
    func,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def generate_id():
    return str(uuid.uuid4())


class Contact(Base):
    __tablename__ = "contacts"

    id = Column(String, primary_key=True, default=generate_id)
    external_id = Column(String, nullable=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    tags_json = Column(Text, nullable=True)
    channels_json = Column(Text, nullable=True)
    opt_out = Column(Boolean, default=False, nullable=False)
    opt_out_reason = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("ix_contacts_phone", "phone"),
        Index("ix_contacts_email", "email"),
    )


class Group(Base):
    __tablename__ = "groups"

    id = Column(String, primary_key=True, default=generate_id)
    name = Column(String, nullable=False)
    numero_reuniao = Column(String, nullable=True)
    data = Column(String, nullable=True)
    local = Column(String, nullable=True)
    link = Column(String, nullable=True)
    programacao = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class Category(Base):
    __tablename__ = "categories"

    id = Column(String, primary_key=True, default=generate_id)
    group_id = Column(String, ForeignKey("groups.id"), nullable=False)
    name = Column(String, nullable=False)
    slug = Column(String, nullable=False)
    option_number = Column(Integer, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("group_id", "option_number", name="uq_category_group_option"),
        UniqueConstraint("group_id", "slug", name="uq_category_group_slug"),
    )


class ContactGroup(Base):
    __tablename__ = "contact_groups"

    id = Column(String, primary_key=True, default=generate_id)
    contact_id = Column(String, ForeignKey("contacts.id"), nullable=False)
    group_id = Column(String, ForeignKey("groups.id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("contact_id", "group_id", name="uq_contact_group"),
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=generate_id)
    contact_id = Column(String, ForeignKey("contacts.id"), nullable=False)
    group_id = Column(String, ForeignKey("groups.id"), nullable=False)
    status = Column(String, nullable=False, default="prompt_queued")
    category_id = Column(String, ForeignKey("categories.id"), nullable=True)
    last_prompt_at = Column(DateTime, nullable=True)
    last_response_at = Column(DateTime, nullable=True)
    response_text = Column(Text, nullable=True)
    last_channel = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("contact_id", "group_id", name="uq_conversation_contact_group"),
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=generate_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False)
    contact_id = Column(String, ForeignKey("contacts.id"), nullable=False)
    group_id = Column(String, ForeignKey("groups.id"), nullable=False)
    category_id = Column(String, ForeignKey("categories.id"), nullable=True)
    channel = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    dedupe_key = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime, server_default=func.now())


class Delivery(Base):
    __tablename__ = "deliveries"

    id = Column(String, primary_key=True, default=generate_id)
    message_id = Column(String, ForeignKey("messages.id"), nullable=False)
    status = Column(String, nullable=False, default="pending")
    attempts = Column(Integer, nullable=False, default=0)
    provider = Column(String, nullable=True)
    provider_message_id = Column(String, nullable=True)
    last_error = Column(Text, nullable=True)
    next_attempt_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    sent_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("message_id", name="uq_delivery_message"),
        Index("ix_delivery_status", "status"),
    )


class LogEntry(Base):
    __tablename__ = "logs"

    id = Column(String, primary_key=True, default=generate_id)
    level = Column(String, nullable=False)
    event = Column(String, nullable=False)
    payload_json = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
