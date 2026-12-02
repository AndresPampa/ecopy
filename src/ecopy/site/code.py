"""Resaltado de los ejemplos de las guías, en el build y sin JavaScript.

Devuelve tokens `(clase, texto)` y no HTML: la plantilla escribe cada texto con autoescape,
así que el código nunca pasa por `Markup`. Los colores van en `site.css` (`.tok-<clase>`),
con lo que la CSP no cambia.
"""

from __future__ import annotations

from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String, _TokenType

# Pocas clases a propósito: palabra clave, cadena, comentario, número y nombre a mirar.
KINDS = frozenset({"k", "s", "c", "n", "f"})

_CLASSES: tuple[tuple[_TokenType, str], ...] = (
    (Keyword, "k"),
    (Operator.Word, "k"),
    (String, "s"),
    (Comment, "c"),
    (Number, "n"),
    (Name.Function, "f"),
    (Name.Class, "f"),
    (Name.Builtin, "f"),
    (Name.Decorator, "f"),
)

# Sin agregar ni quitar saltos de línea: lo que sale tiene que ser el texto original.
_LEXER = PythonLexer(stripnl=False, ensurenl=False)


def _kind(token: _TokenType) -> str:
    return next((kind for parent, kind in _CLASSES if token in parent), "")


def tokens(source: str) -> tuple[tuple[str, str], ...]:
    """Tokens de `source` con su clase ("" si va sin color); juntos, los de igual clase."""
    merged: list[tuple[str, str]] = []
    for token, text in _LEXER.get_tokens(source):
        kind = _kind(token)
        if merged and merged[-1][0] == kind:
            merged[-1] = (kind, merged[-1][1] + text)
        elif text:
            merged.append((kind, text))
    # Pygments normaliza `\r`: si el texto cambió, mejor sin color que distinto del original.
    if "".join(text for _, text in merged) != source:
        return (("", source),) if source else ()
    return tuple(merged)
