import argparse
import csv
import json

from sqlalchemy import select

from app.config import settings
from app.db import init_db, get_session
from app.models import Contact, ContactGroup


def _parse_list(value, fallback):
    if value:
        parts = [v.strip() for v in value.replace(";", ",").split(",") if v.strip()]
        return parts
    return fallback


def _find_contact(session, external_id, phone, email):
    if external_id:
        contact = session.execute(
            select(Contact).where(Contact.external_id == external_id)
        ).scalar_one_or_none()
        if contact:
            return contact
    if phone:
        contact = session.execute(
            select(Contact).where(Contact.phone == phone)
        ).scalar_one_or_none()
        if contact:
            return contact
    if email:
        contact = session.execute(
            select(Contact).where(Contact.email == email)
        ).scalar_one_or_none()
        if contact:
            return contact
    return None


def main():
    parser = argparse.ArgumentParser(description="Import contacts from CSV")
    parser.add_argument("--csv", required=True)
    parser.add_argument("--group-id", required=True)
    parser.add_argument("--channels", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    default_channels = _parse_list(args.channels, settings.default_channels)

    init_db()
    session = get_session()
    created = 0
    updated = 0
    linked = 0

    try:
        with open(args.csv, "r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                external_id = row.get("id") or row.get("external_id") or ""
                name = row.get("nome") or row.get("name") or ""
                phone = row.get("telefone") or row.get("phone") or ""
                email = row.get("email") or ""
                tags = _parse_list(row.get("tags") or row.get("tags_opcionais") or "", [])
                channels = _parse_list(row.get("channels") or "", default_channels)

                contact = _find_contact(session, external_id, phone, email)
                if contact:
                    contact.name = name or contact.name
                    contact.phone = phone or contact.phone
                    contact.email = email or contact.email
                    contact.tags_json = json.dumps(tags, ensure_ascii=True)
                    contact.channels_json = json.dumps(channels, ensure_ascii=True)
                    updated += 1
                else:
                    contact = Contact(
                        external_id=external_id or None,
                        name=name or "",
                        phone=phone or None,
                        email=email or None,
                        tags_json=json.dumps(tags, ensure_ascii=True),
                        channels_json=json.dumps(channels, ensure_ascii=True),
                        opt_out=False,
                    )
                    session.add(contact)
                    session.flush()
                    created += 1

                existing_link = session.execute(
                    select(ContactGroup)
                    .where(ContactGroup.contact_id == contact.id)
                    .where(ContactGroup.group_id == args.group_id)
                ).scalar_one_or_none()
                if not existing_link:
                    session.add(ContactGroup(contact_id=contact.id, group_id=args.group_id))
                    linked += 1

        if args.dry_run:
            session.rollback()
        else:
            session.commit()

        print("created:", created)
        print("updated:", updated)
        print("linked:", linked)
    finally:
        session.close()


if __name__ == "__main__":
    main()
