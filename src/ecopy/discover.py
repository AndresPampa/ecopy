"""Descubrir (8b): qué repos nuevos de Python se muestran. Toda la política vive acá, sin I/O.

Recibe los candidatos de la búsqueda de GitHub y devuelve los elegidos, limpios, con cuántos
sacó cada filtro. El orden final es `(-stars, repo_id)`: ni el tope por dueño ni el corte
dependen del orden en que respondió la API.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from ecopy.models import DiscoveredRepo, DiscoverReport, RepoCandidate
from ecopy.text import clean_text

LIMIT = 50
PER_OWNER = 2
MIN_AGE_DAYS = 14
WINDOW_DAYS = 90
MIN_STARS = 50
DESCRIPTION_MAX = 200
TOPICS_MAX = 5

SEARCH_EVERY_DAYS = 7
"""El paso corre todos los días pero busca solo si la última búsqueda buena tiene 7 días o más."""
DISCOVER_STALE_AFTER = 10
"""Días de calendario UTC: con una lista así de vieja, la portada la oculta y la corrida falla."""

_FULL_NAME = re.compile(r"[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}")
_TOPIC = re.compile(r"[a-z0-9-]{1,50}")
_LICENSE = re.compile(r"[A-Za-z0-9.+-]{1,64}")


@dataclass(frozen=True)
class Selection:
    chosen: tuple[DiscoveredRepo, ...]
    candidates: int
    dropped: Mapping[str, int]
    """Cuántos sacó cada filtro (solo conteos, ningún nombre). El corte en `limit` no cuenta."""


def _today(now: datetime) -> date:
    return now.astimezone(UTC).date()


def query(now: datetime, *, window_days: int = WINDOW_DAYS) -> str:
    """La búsqueda de GitHub: Python, creados en la ventana (día UTC), con estrellas mínimas."""
    since = _today(now) - timedelta(days=window_days)
    return (
        f"language:Python created:>={since.isoformat()} stars:>={MIN_STARS}"
        " fork:false archived:false template:false"
    )


def valid_full_name(full_name: str) -> bool:
    if not _FULL_NAME.fullmatch(full_name):
        return False
    return full_name.split("/")[1] not in {".", ".."}


def clean_topics(topics: Iterable[str]) -> tuple[str, ...]:
    return tuple(topic for topic in topics if _TOPIC.fullmatch(topic))[:TOPICS_MAX]


def clean_license(spdx: str | None) -> str | None:
    return spdx if spdx is not None and _LICENSE.fullmatch(spdx) else None


def clean_repo(repo: DiscoveredRepo) -> DiscoveredRepo | None:
    """Las reglas de limpieza sobre un repo ya guardado; None si el nombre no es válido."""
    if not valid_full_name(repo.full_name):
        return None
    return DiscoveredRepo(
        repo_id=repo.repo_id,
        full_name=repo.full_name,
        description=clean_text(repo.description, DESCRIPTION_MAX),
        created_at=repo.created_at,
        license=clean_license(repo.license),
        topics=clean_topics(repo.topics),
        stars=repo.stars,
    )


def clean(candidate: RepoCandidate) -> DiscoveredRepo | None:
    """Lo que se guarda de un candidato, limpio; None si su `full_name` no es válido."""
    return clean_repo(
        DiscoveredRepo(
            repo_id=candidate.repo_id,
            full_name=candidate.full_name,
            description=candidate.description,
            created_at=candidate.created_at,
            license=candidate.license,
            topics=candidate.topics,
            stars=candidate.stars,
        )
    )


def _reason(
    candidate: RepoCandidate,
    *,
    excluded: frozenset[int],
    today: date,
    window_days: int,
    min_age_days: int,
) -> str | None:
    """El primer filtro que saca al candidato, en el orden del diseño; None si pasa todos."""
    age = (today - candidate.created_at.astimezone(UTC).date()).days
    checks = (
        ("fork", candidate.fork),
        ("archived", candidate.archived),
        ("disabled", candidate.disabled),
        ("template", candidate.is_template),
        ("mirror", candidate.mirror_url is not None),
        ("not_public", candidate.visibility != "public"),
        ("language", candidate.language != "Python"),
        ("too_old", age > window_days),
        ("excluded", candidate.repo_id in excluded),
        ("too_young", age < min_age_days),
        ("invalid_name", not valid_full_name(candidate.full_name)),
    )
    return next((reason for reason, failed in checks if failed), None)


def select(
    candidates: Iterable[RepoCandidate],
    *,
    excluded: frozenset[int],
    now: datetime,
    limit: int = LIMIT,
    per_owner: int = PER_OWNER,
    min_age_days: int = MIN_AGE_DAYS,
    window_days: int = WINDOW_DAYS,
) -> Selection:
    dropped: Counter[str] = Counter()
    seen: set[int] = set()
    passing: list[RepoCandidate] = []
    total = 0
    today = _today(now)
    for candidate in candidates:
        total += 1
        if candidate.repo_id in seen:
            dropped["duplicate"] += 1
            continue
        seen.add(candidate.repo_id)
        reason = _reason(
            candidate,
            excluded=excluded,
            today=today,
            window_days=window_days,
            min_age_days=min_age_days,
        )
        if reason:
            dropped[reason] += 1
        else:
            passing.append(candidate)

    per: Counter[str] = Counter()
    chosen: list[DiscoveredRepo] = []
    for candidate in sorted(passing, key=lambda c: (-c.stars, c.repo_id)):
        if len(chosen) == limit:
            break
        repo = clean(candidate)
        if repo is None:  # no pasa: el nombre ya se validó en `_reason`
            continue
        owner = repo.full_name.split("/")[0].lower()
        if per[owner] >= per_owner:
            dropped["per_owner"] += 1
            continue
        per[owner] += 1
        chosen.append(repo)
    return Selection(tuple(chosen), total, dict(dropped))


def _searches(runs: Iterable[DiscoverReport]) -> list[DiscoverReport]:
    return [run for run in runs if run.kind == "search"]


def last_search(runs: Iterable[DiscoverReport]) -> datetime | None:
    """Cuándo fue la última búsqueda buena (una poda no cuenta)."""
    good = [run.captured_at for run in _searches(runs) if run.status == "ok"]
    return max(good, default=None)


def due(runs: Iterable[DiscoverReport], now: datetime) -> bool:
    last = last_search(runs)
    return last is None or (_today(now) - _today(last)).days >= SEARCH_EVERY_DAYS


def days_without_list(runs: Iterable[DiscoverReport], now: datetime) -> int | None:
    """Días desde la última búsqueda buena; sin ninguna, desde el primer intento (None: nada)."""
    runs = list(runs)
    since = last_search(runs) or min((r.captured_at for r in _searches(runs)), default=None)
    return None if since is None else (_today(now) - _today(since)).days
