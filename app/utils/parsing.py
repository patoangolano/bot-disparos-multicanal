import re

from .text import normalize_text


def is_opt_out(text):
    norm = normalize_text(text)
    if not norm:
        return False
    tokens = ["sair", "stop", "cancelar", "cancel", "optout", "opt-out"]
    return any(token in norm for token in tokens)


def parse_category_choice(text, categories):
    norm = normalize_text(text)
    if not norm:
        return None

    match = re.search(r"\b(\d{1,2})\b", norm)
    if match:
        number = int(match.group(1))
        for category in categories:
            if category.option_number == number:
                return category

    trimmed = norm.replace("categoria ", "").strip()
    for category in categories:
        cat_norm = normalize_text(category.name)
        if not cat_norm:
            continue
        if cat_norm == trimmed or cat_norm in norm:
            return category

    return None
