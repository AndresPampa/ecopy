"""Ingesta: decide qué pedir, valida antes de escribir y deja registro de la corrida."""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from typing import Literal, Protocol

from ecopy import discover, releases
from ecopy.models import (
    Batch,
    DailyDownload,
    DailyTotal,
    DatasetCounts,
    DiscoverReport,
    DiscoverSnapshot,
    DiscoverStar,
    DiscoverStarsBatch,
    FeedEntry,
    PackageRelease,
    PackageReleaseBatch,
    PackageReleasesReport,
    Problem,
    PythonMinorMonth,
    ReferenceReport,
    Run,
    RunReport,
    SearchPage,
    SourceOutcome,
    StarsReport,
    StarTotal,
    StarTotalsBatch,
    StarWeek,
    StarWeeksBatch,
)
from ecopy.quality import SOURCE_START
from ecopy.sources.clickpy import ClickPy, MalformedResponse, SourceError
from ecopy.sources.endoflife import EndOfLife
from ecopy.sources.github import BudgetExhausted, GitHub, RateLimited
from ecopy.sources.peps import PepIndex
from ecopy.sources.pypi import ProjectNotFound
from ecopy.store import ImmutabilityError, Store
from ecopy.validate import RECENT_DAYS, Candidates, History, check, check_cycles, check_peps

REOBSERVE_DAYS = 7

Acquisition = Literal["backfill", "observed"]


@dataclass(frozen=True)
class _Planned:
    batch: Batch
    dataset: str
    acquisition: Acquisition


def python_cutoff(end: date) -> date:
    """Primer día del primer mes que `end` no llega a cerrar."""
    return (end + timedelta(days=1)).replace(day=1)


def _window_start(last_saved: date, reobserve_days: int) -> date:
    return last_saved - timedelta(days=reobserve_days - 1)


def _fetch_downloads(
    projects: Sequence[str], source: ClickPy, last_days: dict[str, date], end: date, reobserve: int
) -> list[_Planned]:
    new = [p for p in projects if p not in last_days]
    known = [p for p in projects if p in last_days]
    planned = []
    if new:
        batch = source.daily_downloads(new, SOURCE_START, end)
        planned.append(_Planned(batch, "downloads_daily", "backfill"))
    if known:
        # Ancla común: un paquete sin descargas desde hace años no arrastra a los demás.
        start = _window_start(max(last_days[p] for p in known), reobserve)
        if start <= end:
            batch = source.daily_downloads(known, start, end)
            planned.append(_Planned(batch, "downloads_daily", "observed"))
    return planned


def _fetch_totals(source: ClickPy, saved: dict[date, int], end: date, reobserve: int) -> _Planned:
    if not saved:
        return _Planned(source.pypi_daily_totals(SOURCE_START, end), "pypi_total_daily", "backfill")
    start = min(_window_start(max(saved), reobserve), end)
    return _Planned(source.pypi_daily_totals(start, end), "pypi_total_daily", "observed")


def _fetch_python(source: ClickPy, saved: dict, end: date) -> _Planned | None:
    """Cada pasada lee toda la tabla: solo se trae cuando falta un mes cerrado."""
    cutoff = python_cutoff(end)
    last_closed = (cutoff - timedelta(days=1)).replace(day=1)
    if saved and max(saved) >= last_closed:
        return None
    acquisition: Acquisition = "observed" if saved else "backfill"
    return _Planned(source.python_minor_monthly(before=cutoff), "python_minor_monthly", acquisition)


def _candidates(planned: Sequence[_Planned]) -> Candidates:
    rows: dict[str, list] = defaultdict(list)
    for item in planned:
        rows[item.dataset].extend(item.batch.rows)
    return Candidates(
        totals=tuple(rows["pypi_total_daily"]),
        downloads=tuple(rows["downloads_daily"]),
        python=tuple(rows["python_minor_monthly"]),
    )


def ingest(
    projects: Sequence[str],
    source: ClickPy,
    store: Store,
    *,
    now: datetime,
    reobserve_days: int = REOBSERVE_DAYS,
) -> RunReport:
    """Trae lo que falta y lo escribe si pasa la validación. Nunca deja datos rechazados."""
    captured = now.astimezone(UTC)
    report_id = f"{captured:%Y%m%dT%H%M%SZ}"
    end = captured.date() - timedelta(days=1)
    totals = store.pypi_daily_totals()
    last_days = store.last_days()

    def finish(
        status: Literal["ok", "failed"],
        problems: Sequence[Problem] = (),
        datasets: dict[str, DatasetCounts] | None = None,
        last_day: date | None = None,
    ) -> RunReport:
        last_day = last_day or max(totals, default=None)
        report = RunReport(report_id, captured, status, tuple(problems), datasets or {}, last_day)
        store.record_run(report)
        return report

    def attempt() -> RunReport:
        planned = [
            *_fetch_downloads(projects, source, last_days, end, reobserve_days),
            _fetch_totals(source, totals, end, reobserve_days),
        ]
        python = _fetch_python(source, store.python_minor_monthly(), end)
        if python:
            planned.append(python)

        candidates = _candidates(planned)
        problems = check(candidates, History(totals, last_days), projects=projects, as_of=end)
        if problems:
            return finish("failed", problems)

        counts: dict[str, DatasetCounts] = {}
        for item in planned:
            run = Run(f"{report_id}-{item.acquisition}", captured, item.acquisition)
            result = store.append(item.batch, run)
            previous = counts.get(item.dataset, DatasetCounts(0, 0))
            counts[item.dataset] = DatasetCounts(
                previous.new_rows + result.new_rows, previous.revised_rows + result.revised_rows
            )
        newest = max([*totals, *(row.date for row in candidates.totals)], default=None)
        return finish("ok", datasets=counts, last_day=newest)

    try:
        return attempt()
    except SourceError as error:
        return finish("failed", [Problem("source_error", "", str(error))])
    except Exception as error:
        # Sin este registro el sitio no mostraría "Actualización fallida" (auditoría run-1).
        finish("failed", [Problem("internal_error", "", repr(error))])
        raise


def validate_store(projects: Sequence[str], store: Store, *, now: datetime) -> list[Problem]:
    """Aplica las reglas de la corrida a los últimos días guardados."""
    as_of = now.astimezone(UTC).date() - timedelta(days=1)
    totals = store.pypi_daily_totals()
    recent = sorted(totals)[-RECENT_DAYS:]
    first = recent[0] if recent else date.max
    series = store.daily_downloads(projects)
    downloads = tuple(
        DailyDownload(project, day, value)
        for project, days in series.items()
        for day, value in days.items()
        if day >= first
    )
    python = tuple(
        PythonMinorMonth(month, minor, value)
        for month, minors in store.python_minor_monthly().items()
        for minor, value in minors.items()
    )
    candidates = Candidates(
        totals=tuple(DailyTotal(day, totals[day]) for day in recent),
        downloads=downloads,
        python=python,
    )
    return check(candidates, History(totals, store.last_days()), projects=projects, as_of=as_of)


def star_part(repo: str) -> int:
    """Mitad (1 o 2) de las corridas de estrellas a la que va un repo.

    Estable: depende solo del nombre, no del resto del catálogo, para que sumar o quitar
    librerías no cambie de día a los repos que ya estaban.
    """
    digest = hashlib.sha256(repo.lower().encode()).digest()
    return 1 + digest[0] % 2


def ingest_stars(
    repos: Sequence[str], source: GitHub, store: Store, *, now: datetime
) -> StarsReport:
    """Completa la historia de los repos que no la tienen y actualiza los demás.

    Guarda una vez por corrida, aun si se interrumpe, y solo repos completos: la siguiente
    corrida retoma por los que falten.
    """
    captured = now.astimezone(UTC)
    report_id = f"{captured:%Y%m%dT%H%M%SZ}"
    done = store.backfilled_repos()
    # Primero la actualización de los que ya tienen historia: es barata (unas 2 consultas) y no
    # puede quedar sin presupuesto por las historias completas de los repos nuevos.
    plan = [(r, "observed") for r in repos if r in done]
    plan += [(r, "backfill") for r in repos if r not in done]
    weeks: dict[str, list[StarWeek]] = {"backfill": [], "observed": []}
    totals: dict[str, list[StarTotal]] = {"backfill": [], "observed": []}
    finished: dict[str, list[str]] = {"backfill": [], "observed": []}
    failed: list[tuple[str, str]] = []
    moved: list[tuple[str, str]] = []
    stopped: str | None = None
    attempted = 0

    def save() -> None:
        for kind in ("backfill", "observed"):
            run = Run(f"{report_id}-{kind}", captured, kind)
            store.append(StarWeeksBatch("github", tuple(weeks[kind])), run)
            store.append(StarTotalsBatch("github", tuple(totals[kind])), run)

    try:
        for repo, kind in plan:
            fetch = source.full_history if kind == "backfill" else source.recent
            try:
                stars = fetch(repo)
            except BudgetExhausted:
                stopped = "budget"
                break
            except RateLimited:
                stopped = "rate_limited"
                break
            except SourceError as error:
                attempted += 1
                failed.append((repo, str(error)))
                continue
            attempted += 1
            weeks[kind].extend(stars.weeks)
            totals[kind].append(StarTotal(repo, captured.date(), stars.stars))
            finished[kind].append(repo)
            if stars.full_name.lower() != repo.lower():
                moved.append((repo, stars.full_name))
    finally:
        save()

    report = StarsReport(
        id=report_id,
        captured_at=captured,
        status="complete" if stopped is None and not failed else "partial",
        requests=source.requests,
        backfilled=tuple(finished["backfill"]),
        updated=tuple(finished["observed"]),
        pending=len(plan) - attempted,
        failed=tuple(failed),
        moved=tuple(moved),
        stopped=stopped,
    )
    store.record_stars_run(report)
    return report


def ingest_reference(
    peps: PepIndex,
    cycles: EndOfLife,
    store: Store,
    *,
    expected: Mapping[str, date],
    now: datetime,
) -> ReferenceReport:
    """Captura PEPs y ciclos de Python, cada fuente por su lado, y registra la corrida aparte.

    Un error de la fuente o una captura rechazada quedan en el registro y no se escribe esa
    fuente. Un error inesperado también se registra, pero se relanza después de terminar la
    otra fuente: un bug no tiene que quedar escondido.
    """
    captured = now.astimezone(UTC)
    report_id = f"{captured:%Y%m%dT%H%M%SZ}"
    today = captured.date()

    def capture_peps() -> tuple[Batch, list[Problem]]:
        batch = peps.fetch()
        return batch, check_peps(batch)

    def capture_cycles() -> tuple[Batch, list[Problem]]:
        batch = cycles.python()
        return batch, check_cycles(batch, expected=expected, today=today)

    plan: dict[str, Callable[[], tuple[Batch, list[Problem]]]] = {
        "peps": capture_peps,
        "endoflife": capture_cycles,
    }
    outcomes: dict[str, SourceOutcome] = {}
    unexpected: Exception | None = None
    for name, fetch in plan.items():
        try:
            batch, problems = fetch()
            if problems:
                outcomes[name] = SourceOutcome("failed", tuple(problems), 0, 0)
                continue
            result = store.append(batch, Run(f"{report_id}-{name}", captured, "observed"))
            outcomes[name] = SourceOutcome("ok", (), result.new_rows, result.revised_rows)
        except SourceError as error:
            outcomes[name] = SourceOutcome(
                "failed", (Problem("source_error", name, str(error)),), 0, 0
            )
        except Exception as error:
            outcomes[name] = SourceOutcome(
                "failed", (Problem("internal_error", name, repr(error)),), 0, 0
            )
            unexpected = unexpected or error
    report = ReferenceReport(report_id, captured, outcomes)
    store.record_reference_run(report)
    if unexpected:
        raise unexpected
    return report


class _SearchSource(Protocol):
    requests: int

    def search_repositories(self, query: str, page: int) -> SearchPage: ...


class _DiscoverFailed(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.problem = Problem(code, "discover", detail)


_SEARCH_PAGE = 100
_MIN_PAGES = 2


def ingest_discover(
    source: _SearchSource,
    store: Store,
    *,
    excluded: frozenset[int],
    now: datetime,
    max_pages: int = 5,
) -> DiscoverReport:
    """Busca repos nuevos, elige los 50 y guarda números e instantánea; registra la corrida.

    Orden: todas las páginas → `select` → `append` en `discover_stars` → reemplazo de
    `latest.json` → registro. Cualquier falla antes del `append` no escribe nada y deja la
    instantánea anterior. Un error inesperado se registra y se relanza.
    """
    captured = now.astimezone(UTC)
    report_id = f"{captured:%Y%m%dT%H%M%SZ}"
    query = discover.query(captured)
    candidates: list = []
    pages = new_rows = 0
    selection = discover.Selection((), 0, {})
    problems: tuple[Problem, ...] = ()
    unexpected: Exception | None = None

    def fetch(page: int) -> SearchPage:
        result = source.search_repositories(query, page)
        if result.incomplete_results:
            result = source.search_repositories(query, page)
        if result.incomplete_results:
            raise _DiscoverFailed("incomplete_results", f"página {page} incompleta dos veces")
        return result

    try:
        for page in range(1, max_pages + 1):
            result = fetch(page)
            pages += 1
            candidates.extend(result.items)
            selection = discover.select(candidates, excluded=excluded, now=captured)
            if len(result.items) < _SEARCH_PAGE:
                break
            if page >= _MIN_PAGES and len(selection.chosen) >= discover.LIMIT:
                break
        if len(selection.chosen) < discover.LIMIT:
            raise _DiscoverFailed(
                "too_few", f"{len(selection.chosen)} repos después de {pages} páginas"
            )
        rows = tuple(DiscoverStar(r.repo_id, captured.date(), r.stars) for r in selection.chosen)
        run = Run(f"{report_id}-discover", captured, "observed")
        new_rows = store.append(DiscoverStarsBatch("github", rows), run).new_rows
        snapshot = DiscoverSnapshot(captured, report_id, "github", query, selection.chosen)
        try:
            store.write_discover_snapshot(snapshot)
        except OSError as error:
            raise _DiscoverFailed("snapshot_write", repr(error)) from error
    except _DiscoverFailed as failure:
        problems = (failure.problem,)
    except RateLimited as error:
        problems = (Problem("rate_limited", "discover", str(error)),)
    except BudgetExhausted as error:
        problems = (Problem("budget_exhausted", "discover", str(error)),)
    except SourceError as error:
        problems = (Problem("source_error", "discover", str(error)),)
    except Exception as error:
        problems = (Problem("internal_error", "discover", repr(error)),)
        unexpected = error
    report = DiscoverReport(
        id=report_id,
        captured_at=captured,
        kind="search",
        status="failed" if problems else "ok",
        requests=source.requests,
        pages=pages,
        candidates=selection.candidates,
        dropped=dict(selection.dropped),
        chosen=len(selection.chosen) if not problems else 0,
        new_rows=new_rows,
        problems=problems,
    )
    store.record_discover_run(report)
    if unexpected:
        raise unexpected
    return report


REFERENCE_STALE_AFTER = timedelta(days=7)
"""Más que esto sin una captura buena y la corrida se marca fallida: `/python/` envejece."""


def last_good(runs: Sequence[ReferenceReport]) -> dict[str, datetime]:
    """Hora de la última captura `ok` de cada fuente de referencia."""
    found: dict[str, datetime] = {}
    for report in runs:
        for name, outcome in report.sources.items():
            if outcome.status == "ok":
                found[name] = max(found.get(name, report.captured_at), report.captured_at)
    return found


def stale_sources(runs: Sequence[ReferenceReport], *, now: datetime) -> list[str]:
    """Fuentes sin captura buena hace más de `REFERENCE_STALE_AFTER`. Si nunca anduvieron, se
    cuenta desde su primer intento."""
    good = last_good(runs)
    first_try: dict[str, datetime] = {}
    for report in runs:
        for name in report.sources:
            first_try[name] = min(first_try.get(name, report.captured_at), report.captured_at)
    return sorted(
        name
        for name, tried in first_try.items()
        if now - good.get(name, tried) > REFERENCE_STALE_AFTER
    )


class _ReleasesSource(Protocol):
    requests: int
    invalid_versions: int

    def releases_feed(self, project: str) -> tuple[FeedEntry, ...]: ...

    def version_status(self, project: str, version: str) -> str: ...


RELEASES_DEADLINE = timedelta(minutes=6)
"""La corrida medida tarda unos 2,5 minutos; el job de Actions suma este tope a su presupuesto."""


def _feed_failure(error: SourceError) -> str:
    if isinstance(error, ProjectNotFound):
        return "not_found"
    if isinstance(error, MalformedResponse):
        return "malformed"
    return "source_error"


def ingest_releases(
    source: _ReleasesSource,
    store: Store,
    projects: Sequence[str],
    *,
    now: datetime,
    deadline: timedelta = RELEASES_DEADLINE,
    clock: Callable[[], float] = time.monotonic,
) -> PackageReleasesReport:
    """Versiones recientes de las librerías del catálogo; registra la corrida aparte.

    Por librería: el feed da las versiones nuevas; las de la ventana (del feed o ya guardadas)
    se vuelven a consultar para saber si se retiraron o se borraron. Una falla es de esa
    librería y la corrida sigue. Lo escrito queda aunque la corrida salga `partial` o `failed`:
    son datos válidos. Un error inesperado se registra y se relanza.
    """
    captured = now.astimezone(UTC)
    report_id = f"{captured:%Y%m%dT%H%M%SZ}"
    today = captured.date()
    started = clock()
    by_project: dict[str, dict[str, PackageRelease]] = defaultdict(dict)
    for (project, version), row in store.package_releases().items():
        by_project[project][version] = row
    seen = store.package_release_projects()
    # La librería de arranque rota por día: si el `deadline` corta seguido, no queda siempre
    # la misma cola sin consultar.
    offset = today.toordinal() % len(projects) if projects else 0
    order = [*projects[offset:], *projects[:offset]]
    rows: dict[str, list[PackageRelease]] = {"backfill": [], "observed": []}
    failed: list[tuple[str, str]] = []
    skipped: tuple[str, ...] = ()
    problems: list[Problem] = []
    attempted = checked = status_failed = new = yanked = removed = 0
    unexpected: Exception | None = None
    try:
        for index, project in enumerate(order):
            if clock() - started > deadline.total_seconds():
                skipped = tuple(order[index:])
                break
            attempted += 1
            try:
                feed = source.releases_feed(project)
            except SourceError as error:
                failed.append((project, _feed_failure(error)))
                continue
            stored = by_project.get(project, {})
            in_feed = {entry.version: entry.uploaded_at for entry in feed}
            # Una corrección conserva el `uploaded_at` guardado, no el `pubDate` de hoy.
            uploaded = {**in_feed, **{v: row.uploaded_at for v, row in stored.items()}}
            found = rows["observed" if project in seen else "backfill"]
            for version, uploaded_at in sorted(uploaded.items()):
                status = None
                if releases.in_window(uploaded_at, end=today):
                    checked += 1
                    try:
                        status = source.version_status(project, version)
                    except SourceError:
                        status_failed += 1
                known = stored.get(version)
                if known is None:
                    found.append(PackageRelease(project, version, uploaded_at, status))
                    new += 1
                elif status is not None and status != known.status:
                    found.append(replace(known, status=status))
                else:
                    continue
                yanked += status == "yanked"
                removed += status == "removed"
        for acquisition, suffix in (("backfill", "-releases-backfill"), ("observed", "-releases")):
            if rows[acquisition]:
                run = Run(f"{report_id}{suffix}", captured, acquisition)
                try:
                    store.append(PackageReleaseBatch("pypi", tuple(rows[acquisition])), run)
                except (OSError, ImmutabilityError) as error:
                    problems.append(Problem("write_error", "releases", repr(error)))
    except Exception as error:
        problems.append(Problem("internal_error", "releases", repr(error)))
        unexpected = error
    if problems or (attempted and len(failed) == attempted):
        status = "failed"
    elif skipped or len(failed) * 20 > attempted or status_failed * 20 > checked:
        status = "partial"
    else:
        status = "ok"
    report = PackageReleasesReport(
        id=report_id,
        captured_at=captured,
        status=status,
        projects=attempted,
        failed=tuple(failed),
        skipped=skipped,
        status_checked=checked,
        status_failed=status_failed,
        new_versions=new,
        yanked=yanked,
        removed=removed,
        invalid_versions=source.invalid_versions,
        requests=source.requests,
        seconds=round(clock() - started, 1),
        problems=tuple(problems),
    )
    store.record_package_releases_run(report)
    if unexpected:
        raise unexpected
    return report


RELEASES_STALE_AFTER = timedelta(days=3)
"""Más que esto sin una corrida buena y `ingest` sale con 1: /releases/ envejece."""


def last_good_releases(runs: Sequence[PackageReleasesReport]) -> datetime | None:
    """Hora de la última corrida que trajo datos (`ok` o `partial`)."""
    return max((r.captured_at for r in runs if r.status in ("ok", "partial")), default=None)


def stale_releases(runs: Sequence[PackageReleasesReport], *, now: datetime) -> bool:
    """Sin corrida buena hace más de `RELEASES_STALE_AFTER`; sin ninguna, desde el primer
    intento. Sin intentos, nada envejeció."""
    if not runs:
        return False
    since = last_good_releases(runs) or min(r.captured_at for r in runs)
    return now - since > RELEASES_STALE_AFTER
