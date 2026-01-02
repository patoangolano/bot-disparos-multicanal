from collections import namedtuple

from app.utils.parsing import parse_category_choice, is_opt_out

Category = namedtuple("Category", ["option_number", "name"])


def test_parse_numeric_choice():
    categories = [
        Category(1, "Participante"),
        Category(2, "Palestrante"),
        Category(3, "Fornecedor"),
    ]
    selected = parse_category_choice("2", categories)
    assert selected.name == "Palestrante"


def test_parse_name_choice():
    categories = [
        Category(1, "Participante"),
        Category(2, "Palestrante"),
    ]
    selected = parse_category_choice("Sou palestrante", categories)
    assert selected.name == "Palestrante"


def test_parse_categoria_prefix():
    categories = [
        Category(1, "Participante"),
        Category(2, "Fornecedor"),
    ]
    selected = parse_category_choice("categoria fornecedor", categories)
    assert selected.name == "Fornecedor"


def test_opt_out():
    assert is_opt_out("SAIR agora") is True
