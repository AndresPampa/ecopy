"""Resaltado de los ejemplos de las guías: tokens con clase, sin HTML."""

from hypothesis import given
from hypothesis import strategies as st

from ecopy.site.code import KINDS, tokens


def kinds(source: str) -> dict[str, str]:
    """Texto → clase, para preguntar por un token puntual."""
    return {text.strip(): kind for kind, text in tokens(source) if text.strip()}


@given(st.text())
def test_the_tokens_put_back_together_are_exactly_the_source(source):
    assert "".join(text for _, text in tokens(source)) == source


def test_each_kind_of_token_gets_its_class():
    found = kinds(
        "import json\n"
        "\n"
        "def total(n):\n"
        "    # suma\n"
        '    return len("ab") + 1.5 if n is not None else 0\n'
    )

    assert found["import"] == found["def"] == found["return"] == "k"
    assert found["is"] == found["not"] == found["None"] == "k"
    assert found['"ab"'] == "s"
    assert found["# suma"] == "c"
    assert found["1.5"] == found["0"] == "n"
    assert found["total"] == found["len"] == "f"
    assert found["json"] == ""


def test_names_and_punctuation_go_without_class_and_together():
    assert tokens("a.b(c)") == (("", "a.b(c)"),)


def test_a_class_and_a_decorator_are_names_to_look_at():
    found = kinds("@dataclass\nclass Point:\n    x: int\n")

    assert found["@dataclass"] == found["Point"] == found["int"] == "f"


def test_only_known_kinds_come_out():
    source = 'from a import b\n\n\nclass C(b):\n    """Doc."""\n    x = [1, 0x1F, f"{b}"]\n'

    assert {kind for kind, _ in tokens(source)} <= KINDS | {""}


def test_a_carriage_return_leaves_the_code_without_color_rather_than_changing_it():
    assert tokens("x = 1\r\n") == (("", "x = 1\r\n"),)
