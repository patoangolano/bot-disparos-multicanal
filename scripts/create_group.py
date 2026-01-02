import argparse

from app.db import init_db, get_session
from app.models import Group, Category
from app.utils.text import slugify


def main():
    parser = argparse.ArgumentParser(description="Create group and categories")
    parser.add_argument("--name", required=True)
    parser.add_argument("--numero-reuniao", required=True)
    parser.add_argument("--data", default="")
    parser.add_argument("--local", default="")
    parser.add_argument("--link", default="")
    parser.add_argument("--programacao", default="")
    parser.add_argument("--categories", nargs="+", required=True)
    args = parser.parse_args()

    init_db()
    session = get_session()
    try:
        group = Group(
            name=args.name,
            numero_reuniao=args.numero_reuniao,
            data=args.data,
            local=args.local,
            link=args.link,
            programacao=args.programacao,
        )
        session.add(group)
        session.flush()

        for idx, name in enumerate(args.categories, start=1):
            slug = slugify(name) or f"categoria_{idx}"
            category = Category(
                group_id=group.id,
                name=name,
                slug=slug,
                option_number=idx,
            )
            session.add(category)

        session.commit()
        print("GROUP_ID:", group.id)
    finally:
        session.close()


if __name__ == "__main__":
    main()
