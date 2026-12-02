"""Vista de /python/: une `python_releases.yaml`, endoflife.date, el índice de PEPs y los
destacados curados. Pura: sin E/S.

El YAML manda sobre qué versiones existen y cuándo salen y terminan. endoflife.date solo
aporta el último micro y el fin de bugfixes; si contradice al YAML, la vista lo avisa.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime

from ecopy.catalog import PythonHighlight, PythonRelease
from ecopy.models import (
    DevelopmentVersion,
    HighlightItem,
    Pep,
    PepItem,
    PythonCycle,
    PythonVersionInfo,
    PythonView,
)

LISTED_STATUSES = frozenset({"Final", "Accepted"})


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _versions_of(pep: Pep) -> set[str]:
    return set(pep.python_versions.split(",")) - {""}


def _phase(release: PythonRelease, cycle: PythonCycle | None, today: date) -> str:
    if release.end_of_life is None:
        return "unknown"
    if today >= release.end_of_life:
        return "end_of_life"
    bugfix_until = cycle.bugfix_until if cycle else None
    if bugfix_until is None:
        return "supported"
    return "security" if today >= bugfix_until else "bugfix"


def _item(pep: Pep) -> PepItem:
    return PepItem(
        number=pep.number,
        title=pep.title,
        status=pep.status,
        url=f"https://peps.python.org/pep-{pep.number:04d}/",
    )


def _listed(peps: Mapping[int, Pep], version: str, statuses=LISTED_STATUSES) -> tuple:
    return tuple(
        _item(pep)
        for number, pep in sorted(peps.items())
        if pep.type == "Standards Track" and pep.status in statuses and version in _versions_of(pep)
    )


def _highlight(entry: PythonHighlight) -> HighlightItem:
    source = f"PEP {entry.pep}" if entry.pep is not None else "What's New"
    return HighlightItem(title=entry.title, summary=entry.summary, source=source, url=entry.url)


def _cycle_warnings(
    releases: Sequence[PythonRelease], cycles: Mapping[str, PythonCycle]
) -> list[str]:
    """Solo se comparan las versiones con ciclo completo en el YAML: los huecos de 2.x no
    cuentan como desactualizado."""
    warnings = []
    known = {release.version: release for release in releases}
    for version in sorted(set(cycles) - set(known), key=_key):
        warnings.append(f"{version}: está en endoflife.date y no en python_releases.yaml")
    for release in releases:
        cycle = cycles.get(release.version)
        if cycle is None or release.end_of_life is None:
            continue
        if cycle.released is not None and cycle.released != release.released:
            warnings.append(
                f"{release.version}: salida {release.released} en el YAML, "
                f"{cycle.released} en endoflife.date"
            )
        if cycle.eol is not None and cycle.eol != release.end_of_life:
            warnings.append(
                f"{release.version}: fin de soporte {release.end_of_life} en el YAML, "
                f"{cycle.eol} en endoflife.date"
            )
    return warnings


def _highlight_warnings(highlights: Sequence[PythonHighlight], peps: Mapping[int, Pep]) -> list:
    if not peps:
        return []
    warnings = []
    for entry in highlights:
        if entry.pep is None:
            continue
        pep = peps.get(entry.pep)
        where = f"destacado de {entry.version}"
        if pep is None:
            warnings.append(f"{where}: el PEP {entry.pep} no está en el índice")
        elif entry.version not in _versions_of(pep):
            actual = ", ".join(sorted(_versions_of(pep), key=_key)) or "ninguna versión"
            warnings.append(f"{where}: el PEP {entry.pep} es de {actual}, no de {entry.version}")
    return warnings


def _development(releases: Sequence[PythonRelease], peps: Mapping[int, Pep]):
    if not releases or not peps:
        return None
    major, minor = _key(max((r.version for r in releases), key=_key))
    version = f"{major}.{minor + 1}"
    drafts = sum(
        1 for pep in peps.values() if pep.status == "Draft" and version in _versions_of(pep)
    )
    return DevelopmentVersion(version=version, peps=_listed(peps, version), drafts=drafts)


def python_view(
    *,
    releases: Sequence[PythonRelease],
    cycles: Mapping[str, PythonCycle],
    peps: Mapping[int, Pep],
    highlights: Sequence[PythonHighlight],
    last_ok: Mapping[str, datetime],
    today: date,
) -> PythonView:
    """`today` es la fecha del build: la fase no se congela si las descargas se atrasan."""
    by_version: dict[str, list[HighlightItem]] = {}
    for entry in highlights:
        by_version.setdefault(entry.version, []).append(_highlight(entry))
    versions = []
    for release in sorted(releases, key=lambda r: _key(r.version), reverse=True):
        cycle = cycles.get(release.version)
        versions.append(
            PythonVersionInfo(
                version=release.version,
                released=release.released,
                end_of_life=release.end_of_life,
                phase=_phase(release, cycle, today),
                latest=cycle.latest if cycle else None,
                latest_url=cycle.latest_url if cycle else None,
                highlights=tuple(by_version.get(release.version, ())),
                peps=_listed(peps, release.version),
            )
        )
    return PythonView(
        versions=tuple(versions),
        development=_development(releases, peps),
        consulted={name: moment.date() for name, moment in last_ok.items()},
        warnings=(*_cycle_warnings(releases, cycles), *_highlight_warnings(highlights, peps)),
    )
