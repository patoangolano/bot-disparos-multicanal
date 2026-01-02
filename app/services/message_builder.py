from .template_engine import render_template


def _base_context(contact, group, categories_text=None):
    return {
        "nome": contact.name or "",
        "grupo": group.name or "",
        "numero_reuniao": group.numero_reuniao or "",
        "data": group.data or "",
        "local": group.local or "",
        "link": group.link or "",
        "programacao": group.programacao or "",
        "categorias": categories_text or "",
    }


def build_prompt_message(channel, contact, group, categories):
    categories_text = " ".join([f"{c.option_number}) {c.name}" for c in categories])
    context = _base_context(contact, group, categories_text)
    template = "prompt.md" if channel == "email" else "prompt.txt"
    return render_template(f"{channel}/{template}", context)


def build_clarify_message(channel, contact, group, categories):
    categories_text = " ".join([f"{c.option_number}) {c.name}" for c in categories])
    context = _base_context(contact, group, categories_text)
    template = "clarify.md" if channel == "email" else "clarify.txt"
    return render_template(f"{channel}/{template}", context)


def build_optout_confirm(channel, contact, group):
    context = _base_context(contact, group, "")
    template = "optout_confirm.md" if channel == "email" else "optout_confirm.txt"
    return render_template(f"{channel}/{template}", context)


def build_category_message(channel, contact, group, category):
    ext = "md" if channel == "email" else "txt"
    return render_template(
        f"{channel}/categoria_{category.slug}.{ext}",
        _base_context(contact, group, ""),
    )
