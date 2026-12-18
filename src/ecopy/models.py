"""Tipos compartidos entre módulos (ver docs/design/etapa-1-tracer-bullet.md)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

_SAFE_FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

DailySeries = Mapping[date, int]
"""Descargas por día de un paquete, ordenadas por fecha."""


@dataclass(frozen=True)
class DailyDownload:
    project: str
    date: date
    downloads: int


@dataclass(frozen=True)
class DownloadBatch:
    source: Literal["clickpy"]
    rows: tuple[DailyDownload, ...]


@dataclass(frozen=True)
class DailyTotal:
    """Descargas de todo PyPI en un día: el denominador de las cuotas."""

    date: date
    downloads: int


@dataclass(frozen=True)
class PypiTotalsBatch:
    source: Literal["clickpy"]
    rows: tuple[DailyTotal, ...]


@dataclass(frozen=True)
class PythonMinorMonth:
    """Descargas de todo PyPI en un mes por versión de Python, con el valor crudo de la fuente."""

    month: date
    python_minor: str
    downloads: int


@dataclass(frozen=True)
class PythonMinorBatch:
    source: Literal["clickpy"]
    rows: tuple[PythonMinorMonth, ...]


@dataclass(frozen=True)
class StarWeek:
    """Estrellas netas ganadas en una semana calendario (empieza en domingo)."""

    repo: str
    week: date
    stars: int


@dataclass(frozen=True)
class StarWeeksBatch:
    source: Literal["github"]
    rows: tuple[StarWeek, ...]


@dataclass(frozen=True)
class StarTotal:
    """`stargazers_count` de un repo el día de la corrida."""

    repo: str
    date: date
    stars: int


@dataclass(frozen=True)
class StarTotalsBatch:
    source: Literal["github"]
    rows: tuple[StarTotal, ...]


@dataclass(frozen=True)
class RepoCandidate:
    """Un repo de la búsqueda de GitHub con la forma validada, sin filtrar ni limpiar.

    Solo datos del repo: del dueño queda nada más que el espacio de nombres dentro de
    `full_name` (excepción documentada en el PRD).
    """

    repo_id: int
    full_name: str
    description: str | None
    created_at: datetime
    stars: int
    fork: bool
    archived: bool
    disabled: bool
    is_template: bool
    visibility: str
    language: str | None
    topics: tuple[str, ...]
    license: str | None
    """`spdx_id` de la licencia, tal como viene (p. ej. `NOASSERTION`)."""
    mirror_url: str | None


@dataclass(frozen=True)
class DiscoveredRepo:
    """Un repo elegido para Descubrir, ya limpio: lo único que se guarda y se muestra."""

    repo_id: int
    full_name: str
    description: str | None
    created_at: datetime
    license: str | None
    topics: tuple[str, ...]
    stars: int


@dataclass(frozen=True)
class SearchPage:
    total_count: int
    incomplete_results: bool
    items: tuple[RepoCandidate, ...]


@dataclass(frozen=True)
class DiscoverStar:
    """Estrellas de un repo elegido para Descubrir, el día de la búsqueda. Solo números."""

    repo_id: int
    date: date
    stars: int


@dataclass(frozen=True)
class DiscoverStarsBatch:
    source: Literal["github"]
    rows: tuple[DiscoverStar, ...]


@dataclass(frozen=True)
class DiscoverSnapshot:
    """La lista de Descubrir: se reemplaza entera en cada búsqueda buena (no es append-only)."""

    captured_at: datetime
    run_id: str
    source: Literal["github"]
    query: str
    repos: tuple[DiscoveredRepo, ...]


@dataclass(frozen=True)
class Pep:
    """Un PEP según el índice de peps.python.org. Sin autores: no se guardan identidades."""

    number: int
    title: str
    status: str
    type: str
    python_versions: str
    """Versiones menores que nombra, ordenadas y unidas por coma (`"2.7,3.4"`); vacío si ninguna."""


@dataclass(frozen=True)
class PepBatch:
    source: Literal["peps"]
    rows: tuple[Pep, ...]


@dataclass(frozen=True)
class PythonCycle:
    """Ciclo de una versión menor según endoflife.date; enriquece `python_releases.yaml`."""

    version: str
    released: date | None
    bugfix_until: date | None
    eol: date | None
    latest: str | None
    latest_date: date | None
    latest_url: str | None


@dataclass(frozen=True)
class PythonCycleBatch:
    source: Literal["endoflife"]
    rows: tuple[PythonCycle, ...]


@dataclass(frozen=True)
class FeedEntry:
    """Un ítem del RSS de versiones de PyPI. Del ítem se leen solo título y fecha: el feed trae
    también el email del autor, que nunca se guarda."""

    version: str
    uploaded_at: datetime
    """UTC."""


VersionStatus = Literal["available", "yanked", "removed"]
"""`removed`: PyPI responde 404, la versión se borró."""


@dataclass(frozen=True)
class PackageRelease:
    """Una versión de una librería del catálogo según PyPI (Etapa 8c)."""

    project: str
    version: str
    uploaded_at: datetime
    """UTC, del `pubDate` del feed la primera vez que se vio."""
    status: VersionStatus | None
    """None: nunca se consultó (fuera de la ventana en la primera captura, o la consulta falló)."""


@dataclass(frozen=True)
class PackageReleaseBatch:
    source: Literal["pypi"]
    rows: tuple[PackageRelease, ...]


Batch = (
    DownloadBatch
    | PypiTotalsBatch
    | PythonMinorBatch
    | StarWeeksBatch
    | StarTotalsBatch
    | PepBatch
    | PythonCycleBatch
    | DiscoverStarsBatch
    | PackageReleaseBatch
)


@dataclass(frozen=True)
class AppendResult:
    """Qué escribió una corrida: las filas iguales a la versión vigente no se escriben."""

    paths: list[Path]
    new_rows: int
    revised_rows: int


@dataclass(frozen=True)
class Problem:
    """Por qué se rechaza una corrida."""

    code: str
    dataset: str
    detail: str


@dataclass(frozen=True)
class DatasetCounts:
    new_rows: int
    revised_rows: int


@dataclass(frozen=True)
class RunReport:
    """Registro de una ejecución de la ingesta: mide correcciones y alimenta el aviso del sitio."""

    id: str
    captured_at: datetime
    status: Literal["ok", "failed"]
    problems: tuple[Problem, ...]
    datasets: Mapping[str, DatasetCounts]
    last_day: date | None


@dataclass(frozen=True)
class StarsReport:
    """Qué hizo una corrida de estrellas; va aparte para no tocar el estado del sitio."""

    id: str
    captured_at: datetime
    status: Literal["complete", "partial"]
    requests: int
    backfilled: tuple[str, ...]
    updated: tuple[str, ...]
    pending: int
    failed: tuple[tuple[str, str], ...]
    moved: tuple[tuple[str, str], ...]
    stopped: str | None


@dataclass(frozen=True)
class DiscoverReport:
    """Qué hizo una corrida de Descubrir: solo conteos, ningún `full_name`."""

    id: str
    captured_at: datetime
    kind: Literal["search", "prune"]
    status: Literal["ok", "failed"]
    requests: int
    pages: int
    candidates: int
    dropped: Mapping[str, int]
    chosen: int
    new_rows: int
    problems: tuple[Problem, ...]


@dataclass(frozen=True)
class PackageReleasesReport:
    """Corrida de versiones recientes (8c). Solo nombres de librerías del catálogo y conteos:
    nunca el texto de una respuesta de PyPI."""

    id: str
    captured_at: datetime
    status: Literal["ok", "partial", "failed"]
    projects: int
    """Librerías consultadas (sin contar las `skipped`)."""
    failed: tuple[tuple[str, str], ...]
    """(librería, código): `not_found`, `source_error` o `malformed`."""
    skipped: tuple[str, ...]
    """Sin consultar porque venció el `deadline`."""
    status_checked: int
    status_failed: int
    new_versions: int
    yanked: int
    removed: int
    """Versiones que pasaron a retiradas o borradas en esta corrida."""
    invalid_versions: int
    requests: int
    seconds: float
    problems: tuple[Problem, ...]


@dataclass(frozen=True)
class SourceOutcome:
    """Resultado de una fuente de referencia en una corrida."""

    status: Literal["ok", "failed"]
    problems: tuple[Problem, ...]
    new_rows: int
    revised_rows: int


@dataclass(frozen=True)
class ReferenceReport:
    """Corrida de las fuentes de referencia (PEPs, endoflife.date); no toca el estado del sitio."""

    id: str
    captured_at: datetime
    sources: Mapping[str, SourceOutcome]


@dataclass(frozen=True)
class Run:
    """Una corrida de ingesta: la procedencia que el store sella en lo que escribe."""

    id: str
    captured_at: datetime
    acquisition: Literal["backfill", "observed"]

    def __post_init__(self) -> None:
        if not _SAFE_FILE_NAME.fullmatch(self.id):
            raise ValueError(f"id de corrida inválido para un nombre de archivo: {self.id!r}")
        if self.captured_at.utcoffset() is None:
            raise ValueError("captured_at debe tener zona horaria")


PeriodStatus = Literal["complete", "in_progress", "package_start", "source_gap", "degraded"]
"""Estado de un mes o un año, de más a menos urgente: en curso, desde el primer release del
paquete, con huecos de la fuente, con días degradados, completo."""


class Coverage(BaseModel):
    """Días de un período según el calendario de calidad de la fuente."""

    model_config = ConfigDict(frozen=True)

    expected: int
    gap: int
    degraded: int

    @property
    def with_data(self) -> int:
        return self.expected - self.gap


class MonthPoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    month: date
    """Primer día del mes."""
    downloads: int | None
    """None = sin datos ese mes (los huecos no se interpolan ni se muestran como cero)."""
    status: PeriodStatus
    coverage: Coverage
    share: float | None = None
    """Fracción de todas las descargas de PyPI de ese mes; None sin datos o sin el total."""


class YearTotal(BaseModel):
    model_config = ConfigDict(frozen=True)

    year: int
    downloads: int
    status: PeriodStatus
    coverage: Coverage


class CategoryShare(BaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    downloads: int
    share: float
    """Fracción del total del catálogo."""


class DomainShare(BaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    downloads: int
    share: float
    categories: tuple[CategoryShare, ...]


class Mover(BaseModel):
    model_config = ConfigDict(frozen=True)

    project: str
    category: str
    share: float
    share_change: float
    """Diferencia en puntos de cuota contra el período anterior."""
    rank: int | None
    """Posición entre los paquetes elegibles; None si no tuvo descargas en el período."""
    rank_change: int | None
    """Posiciones ganadas; None si falta alguno de los dos períodos."""


class Newcomer(BaseModel):
    model_config = ConfigDict(frozen=True)

    project: str
    category: str
    rank: int
    """Posición en el top 100 de todo PyPI."""


class VolumeView(BaseModel):
    model_config = ConfigDict(frozen=True)

    total: int
    previous: int | None
    growth: float | None
    """None si no hay período anterior o la comparación cruza una discontinuidad."""
    discontinuities: tuple[date, ...]


class PythonVersionShare(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: str
    downloads: int
    share: float
    """Fracción de las descargas con una versión real de CPython."""


class TimelineEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    date: date
    version: str
    kind: Literal["release", "end_of_life"]


class YearView(BaseModel):
    """Todo lo que muestra la página de un año; serializable para congelarlo."""

    model_config = ConfigDict(frozen=True)

    year: int
    status: Literal["closed", "ytd"]
    methodology_version: int
    period_start: date
    period_end: date
    previous_start: date | None
    previous_end: date | None
    coverage: Coverage
    volume: VolumeView
    catalog_share: float
    """Fracción de todo PyPI que representa el catálogo."""
    domains: tuple[DomainShare, ...]
    movers_up: tuple[Mover, ...]
    movers_down: tuple[Mover, ...]
    newcomers: tuple[Newcomer, ...]
    python_versions: tuple[PythonVersionShare, ...]
    python_unknown_share: float
    python_other_share: float
    timeline: tuple[TimelineEvent, ...]
    share_breaks: tuple[date, ...] = ()
    """Cambios de conteo dentro del período: sus cuotas mezclan dos formas de contar."""
    mover_breaks: tuple[date, ...] = ()
    """Cambios de conteo entre el período anterior y este: los puntos de cuota los cruzan."""
    provisional: bool = Field(default=False, exclude=True)
    """Año cerrado que todavía no se congeló: se calcula en cada build y no se guarda."""


class SiteStatus(BaseModel):
    """Estado de la última actualización que muestra el sitio."""

    model_config = ConfigDict(frozen=True)

    last_updated: date | None = None
    """Fecha UTC de la última corrida aceptada."""
    failed: bool = False
    """La última corrida fue rechazada: las cifras son las de la anterior."""

    def __init__(self, last_updated: date | None = None, failed: bool = False) -> None:
        super().__init__(last_updated=last_updated, failed=failed)


class StarPoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    week: date
    stars: int
    """Estrellas netas acumuladas hasta esa semana."""


class StarsView(BaseModel):
    model_config = ConfigDict(frozen=True)

    repo: str
    total: int
    points: tuple[StarPoint, ...]
    shared_with: tuple[str, ...]
    """Otros paquetes del catálogo que publican desde el mismo repo."""


class GuideView(BaseModel):
    """Guía curada de la ficha: textos EN/ES por idioma y un ejemplo de código."""

    model_config = ConfigDict(frozen=True)

    use: dict[str, str]
    solves: dict[str, str]
    why: dict[str, str]
    example: str
    docs: str | None = None


class LibraryView(BaseModel):
    """Lo que necesita la ficha de una librería, ya calculado."""

    model_config = ConfigDict(frozen=True)

    project: str
    first_date: date
    earlier_downloads: int = 0
    """Descargas que el nombre tuvo antes de su primera versión vigente; no entran en la serie."""
    last_closed_month: MonthPoint | None
    monthly: tuple[MonthPoint, ...]
    yearly: tuple[YearTotal, ...]
    discontinuities: tuple[date, ...] = ()
    """Cambios de nivel de la fuente dentro de la historia del paquete."""
    category: str | None = None
    domain: str | None = None
    tags: tuple[str, ...] = ()
    repo: str | None = None
    renamed_from: str | None = None
    renamed_to: str | None = None
    stars: StarsView | None = None
    guide: GuideView | None = None


class LibraryRow(BaseModel):
    """Una fila de los listados."""

    model_config = ConfigDict(frozen=True)

    project: str
    category: str
    domain: str
    tags: tuple[str, ...]
    month: date | None
    downloads: int | None
    """Del último mes cerrado con datos."""
    trend: tuple[float, ...]
    """Cuota de PyPI de los últimos meses cerrados, de la más vieja a la más nueva."""


class YearShare(BaseModel):
    model_config = ConfigDict(frozen=True)

    year: int
    status: Literal["closed", "ytd"]
    share: float


class CategoryPage(BaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    domain: str
    shares: tuple[YearShare, ...]
    rows: tuple[LibraryRow, ...]


class DomainPage(BaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    shares: tuple[YearShare, ...]
    categories: tuple[CategoryPage, ...]


class ReleaseRow(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: str
    released: date
    end_of_life: date | None
    status: Literal["supported", "end_of_life", "unknown"]


class ReleasesView(BaseModel):
    model_config = ConfigDict(frozen=True)

    as_of: date
    releases: tuple[ReleaseRow, ...]


class DiscoverRow(BaseModel):
    """Un repo de /discover/. El texto viene de GitHub: va con autoescape y sin traducir."""

    model_config = ConfigDict(frozen=True)

    rank: int
    full_name: str
    url: str
    description: str | None
    stars: int
    age_days: int
    license: str | None
    topics: tuple[str, ...]
    in_catalog: bool
    movement: Literal["up", "down", "same", "new"] | None = None
    """Contra la búsqueda anterior, como un ranking musical; `None` si no hay búsqueda anterior."""
    previous_rank: int | None = None


class DiscoverView(BaseModel):
    """La lista de Descubrir con los excluidos ya fuera y la marca "en el catálogo"."""

    model_config = ConfigDict(frozen=True)

    captured_on: date
    age_days: int
    stale: bool
    """10 días o más: la portada oculta el bloque y /discover/ lo avisa."""
    rows: tuple[DiscoverRow, ...]
    previous_on: date | None = None
    """Día de la búsqueda anterior contra la que se mide el movimiento; `None` si no hubo."""

    @property
    def top(self) -> tuple[DiscoverRow, ...]:
        return self.rows[:5]


class ReleaseItem(BaseModel):
    """Una versión de /releases/, la portada o la ficha. La URL de PyPI ya viene armada."""

    model_config = ConfigDict(frozen=True)

    project: str
    version: str
    uploaded_on: date
    """Día UTC."""
    kind: Literal["major", "minor", "patch", "date", "unknown"]
    category: str
    url: str


class ReleaseDay(BaseModel):
    model_config = ConfigDict(frozen=True)

    day: date
    rows: tuple[ReleaseItem, ...]


class LatestRelease(BaseModel):
    """Lo que dice la ficha: la estable más alta y, si es más nueva, la pre-release."""

    model_config = ConfigDict(frozen=True)

    stable: ReleaseItem | None
    pre: ReleaseItem | None


class RecentReleases(BaseModel):
    """Versiones estables de los últimos 7 días según PyPI (Etapa 8c)."""

    model_config = ConfigDict(frozen=True)

    since: date
    until: date
    """Fecha de la última corrida buena: el build es reproducible con los mismos datos."""
    age_days: int
    """Del reloj del build contra `until`."""
    stale: bool
    """Más de 3 días: la portada oculta el bloque y /releases/ lo avisa."""
    days: tuple[ReleaseDay, ...]
    top: tuple[ReleaseItem, ...]
    latest: Mapping[str, LatestRelease]


class BrowseView(BaseModel):
    """Lo que necesitan el catálogo, los dominios, el comparador y los releases."""

    model_config = ConfigDict(frozen=True)

    rows: tuple[LibraryRow, ...]
    domains: tuple[DomainPage, ...]
    releases: ReleasesView
    python: PythonView | None = None
    discover: DiscoverView | None = None
    recent: RecentReleases | None = None
    tags: tuple[str, ...]


class PepItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    number: int
    title: str
    """Texto de la fuente, en inglés: va con autoescape y `lang="en"`."""
    status: str
    url: str


class HighlightItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    title: Mapping[str, str]
    summary: Mapping[str, str]
    source: str
    """`PEP 634` o `What's New`."""
    url: str


class PythonVersionInfo(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: str
    released: date
    end_of_life: date | None
    phase: Literal["bugfix", "security", "supported", "end_of_life", "unknown"]
    latest: str | None = None
    latest_url: str | None = None
    highlights: tuple[HighlightItem, ...] = ()
    peps: tuple[PepItem, ...] = ()


class DevelopmentVersion(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: str
    peps: tuple[PepItem, ...]
    """PEPs aceptados: pueden cambiar hasta la salida."""
    drafts: int


class PythonView(BaseModel):
    """Lo que muestra /python/: el YAML decide qué versiones hay; lo demás suma información."""

    model_config = ConfigDict(frozen=True)

    versions: tuple[PythonVersionInfo, ...]
    development: DevelopmentVersion | None
    consulted: Mapping[str, date]
    """Día de la última captura buena de cada fuente de referencia."""
    warnings: tuple[str, ...] = Field(default=(), exclude=True)
