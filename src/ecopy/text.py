"""Texto de fuentes externas: se limpia antes de guardarlo y se escapa al mostrarlo."""

from __future__ import annotations

import unicodedata


def clean_text(text: str | None, max_len: int) -> str | None:
    """NFC, sin caracteres de control ni de formato (bidi, ancho cero), espacios simples y con tope.

    Devuelve None si no queda nada visible. No reemplaza al autoescape: solo evita que un texto
    se vea distinto de lo que es o que ocupe la página entera.
    """
    if text is None:
        return None
    normalized = unicodedata.normalize("NFC", text)
    kept = "".join(
        " " if char.isspace() else char
        for char in normalized
        if char.isspace() or unicodedata.category(char) not in {"Cc", "Cf"}
    )
    collapsed = " ".join(kept.split())
    if not collapsed:
        return None
    if len(collapsed) > max_len:
        return collapsed[: max_len - 1].rstrip() + "…"
    return collapsed
