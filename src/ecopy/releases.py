"""Versiones recientes de las librerías del catálogo (Etapa 8c): reglas puras, sin red ni store.

La misma `in_window` decide qué versiones se vuelven a consultar en la ingesta y cuáles se
muestran: así nunca se publica una versión cuyo estado no se revisó ese día.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from typing import Literal

from packaging.version import InvalidVersion, Version

from ecopy.models import PackageRelease

_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+!-]{0,63}")


def clean_version(text: str) -> str | None:
    """La versión tal cual si es segura para una URL y una página; None si no.

    Empieza con letra o número (nunca `.` ni `..`), hasta 64 caracteres ASCII. No exige PEP 440:
    una versión legacy existe igual en PyPI, solo se queda sin tipo de cambio.
    """
    return text if _VERSION.fullmatch(text) else None


Kind = Literal["major", "minor", "patch", "date", "unknown"]

WINDOW_DAYS = 7


def _parse(text: str) -> Version | None:
    try:
        return Version(text)
    except InvalidVersion:
        return None


def _stable(version: Version | None) -> bool:
    return version is not None and not version.is_prerelease and not version.is_devrelease


def kind(version: str, earlier: Iterable[str], *, calver: bool) -> Kind:
    """Tipo de cambio contra la estable más alta anterior (PEP 440).

    `date` si la librería versiona por fecha: lo dice el catálogo o el primer número es 2000 o
    más. `unknown` si la versión no es PEP 440 o no hay una estable anterior conocida (el RSS
    trae como mucho 40 versiones). Quien llama pasa en `earlier` solo versiones visibles: una
    retirada o borrada no sirve como anterior.
    """
    current = _parse(version)
    if current is None:
        return "unknown"
    if calver or current.release[0] >= 2000:
        return "date"
    lower = [v for v in map(_parse, earlier) if _stable(v) and v < current]
    if not lower:
        return "unknown"
    previous = max(lower)
    if previous.major != current.major:
        return "major"
    if previous.minor != current.minor:
        return "minor"
    return "patch"


def in_window(uploaded_at: datetime, *, end: date, days: int = WINDOW_DAYS) -> bool:
    """Los `days` días UTC que terminan en `end`, los dos bordes incluidos."""
    day = uploaded_at.astimezone(UTC).date()
    return end - timedelta(days=days - 1) <= day <= end


def _visible(row: PackageRelease) -> bool:
    """Nulo (nunca consultada) cuenta como disponible."""
    return row.status not in ("yanked", "removed")


def recent(rows: Iterable[PackageRelease], *, end: date) -> tuple[PackageRelease, ...]:
    """Estables visibles de la ventana, de la más nueva a la más vieja y después por proyecto."""
    found = [
        row
        for row in rows
        if _visible(row) and _stable(_parse(row.version)) and in_window(row.uploaded_at, end=end)
    ]
    found.sort(key=lambda row: (row.project, row.version))
    found.sort(key=lambda row: row.uploaded_at, reverse=True)
    return tuple(found)


def latest(
    rows: Iterable[PackageRelease],
) -> tuple[PackageRelease | None, PackageRelease | None]:
    """(estable más alta, pre-release más alta si es más nueva que esa) de un proyecto, sin
    retiradas ni borradas. Una versión legacy (no PEP 440) no cuenta como ninguna de las dos."""
    parsed = [(version, row) for row in rows if _visible(row) and (version := _parse(row.version))]
    stable = max(((v, r) for v, r in parsed if _stable(v)), key=lambda pair: pair[0], default=None)
    pre = max(((v, r) for v, r in parsed if not _stable(v)), key=lambda pair: pair[0], default=None)
    if pre is not None and stable is not None and pre[0] < stable[0]:
        pre = None
    return (stable[1] if stable else None, pre[1] if pre else None)
