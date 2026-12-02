"""Limpieza de texto externo antes de guardarlo: sin controles invisibles ni largos sin tope."""

import pytest

from ecopy.text import clean_text


def test_plain_text_passes_unchanged():
    assert clean_text("Structural Pattern Matching", 200) == "Structural Pattern Matching"


def test_bidi_and_control_characters_are_removed():
    assert clean_text("evil‮txt.exe\x00", 200) == "eviltxt.exe"


def test_line_breaks_and_runs_of_spaces_become_one_space():
    assert clean_text("  Unpacking\n\tin   comprehensions ", 200) == "Unpacking in comprehensions"


def test_text_is_normalized_to_nfc():
    assert clean_text("Café", 200) == "Café"


def test_long_text_is_cut_with_an_ellipsis_within_the_limit():
    assert clean_text("abcdefghij", 6) == "abcde…"


@pytest.mark.parametrize("text", ["", "   ", "​‮", None])
def test_text_with_nothing_visible_is_none(text):
    assert clean_text(text, 200) is None
