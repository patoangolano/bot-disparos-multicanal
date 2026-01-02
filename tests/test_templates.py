from types import SimpleNamespace

from app.services.message_builder import build_prompt_message, build_category_message


def test_prompt_template_renders():
    contact = SimpleNamespace(name="Ana")
    group = SimpleNamespace(
        name="Reuniao 123",
        numero_reuniao="123",
        data="2025-01-10",
        local="Auditorio A",
        link="https://exemplo.com",
        programacao="Abertura",
    )
    categories = [
        SimpleNamespace(option_number=1, name="Participante"),
        SimpleNamespace(option_number=2, name="Palestrante"),
    ]
    body = build_prompt_message("sms", contact, group, categories)
    assert "Participante" in body
    assert "Palestrante" in body
    assert "{{" not in body


def test_category_template_renders():
    contact = SimpleNamespace(name="Ana")
    group = SimpleNamespace(
        name="Reuniao 123",
        numero_reuniao="123",
        data="2025-01-10",
        local="Auditorio A",
        link="https://exemplo.com",
        programacao="Abertura",
    )
    category = SimpleNamespace(slug="participante")
    body = build_category_message("sms", contact, group, category)
    assert "Ana" in body
