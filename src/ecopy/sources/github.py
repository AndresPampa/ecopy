"""Adaptador de GitHub: historia de estrellas y búsqueda de repos. Nunca identidades de usuarios.

La cuota se lleva por recurso (`x-ratelimit-resource`): la búsqueda tiene su propio bucket
(30 por minuto con token) y no compite con la cuota por hora de `core`.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx

from ecopy.models import RepoCandidate, SearchPage, StarWeek
from ecopy.sources.clickpy import MalformedResponse, SourceError

_BASE = "https://api.github.com"
_PAGE_SIZE = 30
_MAX_PAGES = 100
_RESERVE = {"core": 100, "search": 2}
"""Consultas que se dejan sin usar de cada recurso, solo con token."""
_SEARCH_PAGE_SIZE = 100
_ATTEMPTS = 4
_SECONDARY_WAIT = 60
_MAX_RETRY_AFTER = 120
"""Una espera más larga corta la corrida: reintentar antes de tiempo arriesga un bloqueo."""


class BudgetExhausted(Exception):
    """Se alcanzó el presupuesto de la corrida o queda poca cuota: se retoma en otra."""


class RateLimited(Exception):
    """GitHub rechazó la consulta por límite de uso."""

    def __init__(self, reset_at: datetime | None) -> None:
        super().__init__(f"límite de GitHub; se libera en {reset_at}")
        self.reset_at = reset_at


@dataclass(frozen=True)
class RepoStars:
    repo: str
    full_name: str
    stars: int
    weeks: tuple[StarWeek, ...]


class GitHub:
    def __init__(
        self,
        client: httpx.Client,
        *,
        token: str | None = None,
        budget: int | None = None,
        sleep: Callable[[float], None] = time.sleep,
        interval: float = 1.0,
        deadline: float | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """`deadline`: segundos de la corrida; al pasarlos corta con RateLimited."""
        self._client = client
        self._token = token
        self._budget = budget
        self._sleep = sleep
        self._interval = interval
        self._remaining: dict[str, int] = {}
        self._clock = clock
        self._deadline_at = clock() + deadline if deadline is not None else None
        self.requests = 0

    def full_history(self, repo: str) -> RepoStars:
        """Todas las semanas del repo, verificadas contra su conteo actual."""
        info = self._get(f"/repos/{repo}")
        weeks: list[StarWeek] = []
        for page in range(1, _MAX_PAGES + 1):
            rows = self._page(repo, page)
            weeks.extend(rows)
            if len(rows) < _PAGE_SIZE:
                break
        stars = _count(info, repo)
        total = sum(week.stars for week in weeks)
        if abs(total - stars) > max(5, stars // 1000):
            raise SourceError(f"{repo}: la historia suma {total} y el repo tiene {stars}")
        return _stars(repo, info, stars, weeks)

    def recent(self, repo: str) -> RepoStars:
        """Las últimas 30 semanas y el conteo actual."""
        info = self._get(f"/repos/{repo}")
        return _stars(repo, info, _count(info, repo), self._page(repo, 1))

    def search_repositories(self, query: str, page: int) -> SearchPage:
        """Una página de `/search/repositories` por estrellas; valida la forma, no filtra."""
        params = {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": _SEARCH_PAGE_SIZE,
            "page": page,
        }
        body = self._get("/search/repositories", params)
        try:
            return SearchPage(
                total_count=_typed(body["total_count"], int),
                incomplete_results=_typed(body["incomplete_results"], bool),
                items=tuple(_candidate(item) for item in _typed(body["items"], list)),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise MalformedResponse(f"búsqueda: respuesta inesperada ({error!r})") from error

    def _page(self, repo: str, page: int) -> list[StarWeek]:
        path = f"/repos/{repo}/stargazers/history"
        rows = self._get(path, {"per_page": _PAGE_SIZE, "page": page})
        try:
            return [
                StarWeek(repo, datetime.fromtimestamp(row["week"], UTC).date(), int(row["total"]))
                for row in rows
            ]
        except (KeyError, TypeError, ValueError) as error:
            raise SourceError(f"{repo}: respuesta inesperada de la historia") from error

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ecopy",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _check_allowance(self, resource: str) -> None:
        if self._budget is not None and self.requests >= self._budget:
            raise BudgetExhausted("presupuesto de la corrida")
        remaining = self._remaining.get(resource)
        if self._token and remaining is not None and remaining < _RESERVE[resource]:
            raise BudgetExhausted(f"poca cuota de {resource}")
        if self._deadline_at is not None and self._clock() >= self._deadline_at:
            raise RateLimited(None)

    def _wait(self, seconds: float) -> None:
        """Duerme, salvo que la espera pase el plazo: así el paso guarda antes de su timeout."""
        if self._deadline_at is not None and self._clock() + seconds > self._deadline_at:
            raise RateLimited(None)
        self._sleep(seconds)

    def _get(self, path: str, params: dict | None = None):
        resource = "search" if path.startswith("/search/") else "core"
        self._check_allowance(resource)
        if self.requests:
            self._wait(self._interval)
        for attempt in range(_ATTEMPTS):
            try:
                response = self._client.get(
                    _BASE + path, params=params, headers=self._headers(), follow_redirects=True
                )
            except httpx.TransportError as error:
                raise SourceError(f"{path}: {type(error).__name__}") from error
            self.requests += 1
            self._track(response, resource)
            if response.status_code == 200:
                try:
                    return response.json()
                except ValueError as error:
                    raise MalformedResponse(f"{path}: la respuesta no es JSON") from error
            if response.status_code not in (403, 429):
                raise SourceError(f"{path}: {response.status_code}")
            self._wait_or_raise(response, attempt)
        raise RateLimited(None)

    def _track(self, response: httpx.Response, resource: str) -> None:
        """Guarda la cuota restante del recurso que dice GitHub (o del que se pidió)."""
        name = response.headers.get("x-ratelimit-resource", resource)
        if name not in _RESERVE:
            return
        remaining = response.headers.get("x-ratelimit-remaining")
        try:
            self._remaining[name] = int(remaining)
        except (TypeError, ValueError):
            self._remaining.pop(name, None)

    def _wait_or_raise(self, response: httpx.Response, attempt: int) -> None:
        retry_after = response.headers.get("retry-after")
        if retry_after is not None:
            try:
                wait = float(retry_after)
            except ValueError:
                raise RateLimited(None) from None
            if not 0 <= wait <= _MAX_RETRY_AFTER:  # también descarta nan e inf
                raise RateLimited(None)
            self._wait(wait)
            return
        if response.headers.get("x-ratelimit-remaining") == "0":
            reset = response.headers.get("x-ratelimit-reset")
            raise RateLimited(datetime.fromtimestamp(int(reset), UTC) if reset else None)
        self._wait(_SECONDARY_WAIT * 2**attempt)


def _count(info: dict, repo: str) -> int:
    try:
        return int(info["stargazers_count"])
    except (KeyError, TypeError, ValueError) as error:
        raise SourceError(f"{repo}: respuesta inesperada del repo") from error


def _stars(repo: str, info: dict, stars: int, weeks: list[StarWeek]) -> RepoStars:
    ordered = tuple(sorted(weeks, key=lambda w: w.week))
    return RepoStars(repo, str(info.get("full_name", repo)), stars, ordered)


def _typed(value, kind: type):
    """`value` si es exactamente de ese tipo (un `bool` no pasa por `int` ni al revés)."""
    if type(value) is not kind:
        raise TypeError(f"se esperaba {kind.__name__}, llegó {type(value).__name__}")
    return value


def _optional(value, kind: type):
    return None if value is None else _typed(value, kind)


def _candidate(item: dict) -> RepoCandidate:
    license_ = _optional(item["license"], dict)
    created = datetime.fromisoformat(_typed(item["created_at"], str))
    if created.tzinfo is None:
        raise ValueError("created_at sin zona horaria")
    return RepoCandidate(
        repo_id=_typed(item["id"], int),
        full_name=_typed(item["full_name"], str),
        description=_optional(item["description"], str),
        created_at=created.astimezone(UTC),
        stars=_typed(item["stargazers_count"], int),
        fork=_typed(item["fork"], bool),
        archived=_typed(item["archived"], bool),
        disabled=_typed(item["disabled"], bool),
        is_template=_typed(item["is_template"], bool),
        visibility=_typed(item["visibility"], str),
        language=_optional(item["language"], str),
        topics=tuple(_typed(topic, str) for topic in _typed(item["topics"], list)),
        license=None if license_ is None else _optional(license_.get("spdx_id"), str),
        mirror_url=_optional(item["mirror_url"], str),
    )
