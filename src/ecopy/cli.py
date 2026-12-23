"""Línea de comandos de ecopy: parser y raíz de composición (`docs/design/etapa-2-*.md`)."""

from __future__ import annotations

import argparse
import contextlib
import functools
import os
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
from pathlib import Path

import httpx

from ecopy import discover
from ecopy.catalog import (
    FIRST_RANKED_YEAR,
    Catalog,
    CatalogError,
    refresh_series_start,
    refresh_top100,
)
from ecopy.metrics import (
    METHODOLOGY_VERSION,
    YearInputs,
    discover_view,
    library_rows,
    library_view,
    recent_releases_view,
    releases_view,
    site_status,
    stars_view,
    taxonomy_view,
    year_view,
)
from ecopy.models import (
    BrowseView,
    DailySeries,
    DiscoverReport,
    DiscoverView,
    Problem,
    PythonView,
    RecentReleases,
    StarsView,
    YearView,
)
from ecopy.pipeline import (
    REFERENCE_STALE_AFTER,
    RELEASES_STALE_AFTER,
    REOBSERVE_DAYS,
    ingest,
    ingest_discover,
    ingest_reference,
    ingest_releases,
    ingest_stars,
    last_good,
    last_good_releases,
    stale_releases,
    stale_sources,
    star_part,
    validate_store,
)
from ecopy.python_info import python_view
from ecopy.site import render_site
from ecopy.sources.clickpy import ClickPy, SourceError
from ecopy.sources.endoflife import EndOfLife
from ecopy.sources.github import GitHub
from ecopy.sources.peps import PepIndex
from ecopy.sources.pypi import PyPI
from ecopy.store import ImmutabilityError, InvalidSnapshot, Store


def make_server(out: Path, port: int) -> ThreadingHTTPServer:
    """Servidor local del sitio que aplica `_headers`, para probar la CSP real."""
    headers = _parse_headers((Path(out) / "_headers").read_text(encoding="utf-8"))

    root = Path(out)
    # Como Pages: la 404 del directorio de idioma pedido, o la de la raíz. Solo nombres que
    # existen en el sitio: un segmento como ".." nunca arma una ruta.
    localized = {page.parent.name: page for page in root.glob("*/404.html")}

    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self) -> None:
            for name, value in headers:
                self.send_header(name, value)
            # Local siempre fresco: sin esto el navegador reusa por heurística HTML o CSS viejos.
            self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def send_error(self, code: int, message: str | None = None, explain: str | None = None):
            segment = self.path.split("?", 1)[0].strip("/").split("/", 1)[0]
            page = localized.get(segment, root / "404.html")
            if code != HTTPStatus.NOT_FOUND or not page.is_file():
                super().send_error(code, message, explain)
                return
            body = page.read_bytes()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    handler = functools.partial(Handler, directory=str(out))
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def _parse_headers(text: str) -> list[tuple[str, str]]:
    pairs = (line.strip().split(": ", 1) for line in text.splitlines() if line.startswith("  "))
    return [(name, value) for name, value in pairs]


REFERENCE_TIMEOUT = 30
"""Las fuentes de referencia responden en menos de un segundo: no esperar como a ClickPy."""


@contextlib.contextmanager
def _client(http: httpx.Client | None, timeout: float = 180) -> Iterator[httpx.Client]:
    """El cliente inyectado no se cierra: es de quien lo creó."""
    if http is not None:
        yield http
        return
    with httpx.Client(timeout=timeout) as client:
        yield client


def _projects(args: argparse.Namespace) -> Sequence[str]:
    return args.project or Catalog.load(args.catalog).projects


def _print_problems(problems: Sequence[Problem]) -> None:
    for problem in problems:
        print(f"ecopy: [{problem.code}] {problem.dataset} {problem.detail}", file=sys.stderr)


def _ingest(args: argparse.Namespace, http: httpx.Client | None, now: datetime) -> int:
    """ClickPy, las fuentes de referencia y las versiones recientes, cada una por su lado.

    Con `--only` corre solo esa. Con `--project` (un subconjunto, para desarrollo) corre solo
    ClickPy. Releases corre aunque las otras fallen o relancen un error, que sale después; el
    código de salida es el peor de los tres.
    """
    if args.project:
        return 0 if args.only else _ingest_downloads(args, http, now)
    if args.only == "reference":
        return _ingest_reference(args, http, now)
    if args.only == "releases":
        return _ingest_releases(args, http, now)
    codes = []
    try:
        codes.append(_ingest_downloads(args, http, now))
        codes.append(_ingest_reference(args, http, now))
    finally:
        codes.append(_ingest_releases(args, http, now))
    return max(codes)


def _ingest_downloads(args: argparse.Namespace, http: httpx.Client | None, now: datetime) -> int:
    projects = _projects(args)
    with _client(http) as client:
        report = ingest(
            projects, ClickPy(client), Store(args.data), now=now, reobserve_days=args.reobserve_days
        )
    if report.status == "failed":
        _print_problems(report.problems)
        return 1
    for name, counts in report.datasets.items():
        print(f"{name}: {counts.new_rows} filas nuevas, {counts.revised_rows} corregidas")
    print(f"datos hasta {report.last_day}")
    return 0


def _ingest_reference(args: argparse.Namespace, http: httpx.Client | None, now: datetime) -> int:
    """Una falla aislada es un aviso; más de `REFERENCE_STALE_AFTER` sin captura buena hace
    fallar el paso, que en Actions sigue (`continue-on-error`) y pone en rojo el job `report`."""
    expected = {
        release.version: release.released
        for release in Catalog.load(args.catalog).python_releases()
        if release.end_of_life is not None
    }
    store = Store(args.data)
    with _client(http, REFERENCE_TIMEOUT) as client:
        report = ingest_reference(
            PepIndex(client), EndOfLife(client), store, expected=expected, now=now
        )
    for name, outcome in report.sources.items():
        if outcome.status == "ok":
            print(f"{name}: {outcome.new_rows} filas nuevas, {outcome.revised_rows} corregidas")
            continue
        _print_problems(outcome.problems)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::warning title=Fuente de referencia::{name} falló; queda la captura anterior")
    stale = stale_sources(store.reference_runs(), now=now)
    if stale:
        days = REFERENCE_STALE_AFTER.days
        print(
            f"ecopy: sin captura buena hace más de {days} días: {', '.join(stale)}", file=sys.stderr
        )
        return 1
    return 0


def _ingest_releases(args: argparse.Namespace, http: httpx.Client | None, now: datetime) -> int:
    """Una corrida `partial` o `failed` es un aviso; más de `RELEASES_STALE_AFTER` sin una
    buena hace fallar el paso (en Actions sigue y pone en rojo el job `report`)."""
    store = Store(args.data)
    with _client(http, REFERENCE_TIMEOUT) as client:
        report = ingest_releases(PyPI(client), store, Catalog.load(args.catalog).projects, now=now)
    print(
        f"releases: {report.projects} librerías, {report.new_versions} versiones nuevas, "
        f"{report.yanked} retiradas, {report.removed} borradas, {report.requests} pedidos"
    )
    _print_problems(report.problems)
    for project, code in report.failed:
        print(f"ecopy: [{code}] releases {project}", file=sys.stderr)
    if report.status != "ok" and os.environ.get("GITHUB_ACTIONS") == "true":
        print(
            f"::warning title=Releases::corrida {report.status}: {len(report.failed)} librerías "
            f"fallidas, {len(report.skipped)} sin consultar, {report.status_failed} estados "
            "sin revisar"
        )
    if stale_releases(store.package_releases_runs(), now=now):
        days = RELEASES_STALE_AFTER.days
        print(f"ecopy: releases sin una corrida buena hace más de {days} días", file=sys.stderr)
        return 1
    return 0


def _validate(args: argparse.Namespace, now: datetime) -> int:
    problems = validate_store(_projects(args), Store(args.data), now=now)
    _print_problems(problems)
    if not problems:
        print("sin problemas")
    return 1 if problems else 0


def _closed_years(totals: DailySeries, as_of: date) -> list[int]:
    years = {day.year for day in totals if day.year >= FIRST_RANKED_YEAR}
    return sorted(year for year in years if date(year, 12, 31) <= as_of)


def _year_views(store: Store, catalog: Catalog, series: dict, as_of: date) -> list[YearView]:
    """Años cerrados desde lo congelado; el año en curso, recalculado.

    Un año cerrado sin congelar se recalcula como provisional: así el deploy diario no se corta
    entre el 1 de enero y el `ecopy freeze` manual, que necesita el top 100 revisado.
    """
    totals = store.pypi_daily_totals()
    inputs = functools.cache(
        lambda: YearInputs(series, totals, store.python_minor_monthly(), catalog)
    )
    views = []
    for year in _closed_years(totals, as_of):
        view = store.frozen_year(year)
        if view is None:
            view = year_view(year, inputs(), as_of=as_of).model_copy(update={"provisional": True})
        views.append(view)
    if as_of.year >= FIRST_RANKED_YEAR and date(as_of.year, 12, 31) > as_of:
        views.append(year_view(as_of.year, inputs(), as_of=as_of))
    return views


def _warn_provisional(years: Sequence[YearView]) -> None:
    pending = [view.year for view in years if view.provisional]
    if not pending:
        return
    message = (
        f"{pending} sin congelar: se publican como cierre provisional. Correr "
        "`ecopy catalog refresh`, revisar el diff de catalog/top100.yaml y `ecopy freeze`"
    )
    print(f"ecopy: {message}", file=sys.stderr)
    # En Actions, una anotación visible en el resumen de la ejecución, sin hacerla fallar.
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title=Año sin congelar::{message}")


def _library_stars(store: Store, catalog: Catalog) -> dict[str, StarsView]:
    """Vista de estrellas por paquete; un repo compartido aparece en todos sus paquetes."""
    repos = catalog.repos()
    weeks, counts = store.star_weeks(repos), store.star_totals(repos)
    views = {}
    for repo, history in weeks.items():
        projects = catalog.projects_of_repo(repo)
        for project in projects:
            others = tuple(p for p in projects if p != project)
            views[project] = stars_view(repo, history, counts.get(repo, {}), shared_with=others)
    return views


def _warn(title: str, message: str) -> None:
    print(f"ecopy: {message}", file=sys.stderr)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title={title}::{message}")


def _python(store: Store, catalog: Catalog, today: date) -> PythonView:
    view = python_view(
        releases=catalog.python_releases(),
        cycles=store.python_cycles(),
        peps=store.peps(),
        highlights=catalog.python_highlights(),
        last_ok=last_good(store.reference_runs()),
        today=today,
    )
    for warning in view.warnings:
        _warn("Python", warning)
    return view


def _discover_view(store: Store, catalog: Catalog, today: date) -> DiscoverView | None:
    """La lista guardada, sin los excluidos; un archivo inválido es un aviso, no corta el build."""
    try:
        snapshot = store.discover_snapshot()
    except InvalidSnapshot as error:
        _warn("Descubrir", f"data/discover/latest.json inválido, no se publica: {error}")
        return None
    if snapshot is None:
        return None
    return discover_view(
        snapshot,
        excluded=catalog.excluded_repos(),
        catalog_repos=catalog.repos(),
        today=today,
        history=store.discover_stars(),
    )


_DOWNLOADS_DAYS = 30


def _recent_releases(
    store: Store, catalog: Catalog, series: dict, as_of: date, today: date
) -> RecentReleases | None:
    """La ventana sale de la última corrida buena (build reproducible) y la antigüedad, del
    reloj; sin ninguna corrida buena no hay página, bloque ni línea en la ficha."""
    good = last_good_releases(store.package_releases_runs())
    if good is None:
        return None
    since = as_of - timedelta(days=_DOWNLOADS_DAYS - 1)
    downloads = {
        project: sum(n for day, n in days.items() if since <= day <= as_of)
        for project, days in series.items()
    }
    return recent_releases_view(
        store.package_releases().values(),
        catalog=catalog,
        downloads_30d=downloads,
        window_end=good.astimezone(UTC).date(),
        today=today,
    )


def _browse(
    pages,
    years,
    catalog: Catalog,
    as_of: date,
    python: PythonView,
    found: DiscoverView | None,
    recent: RecentReleases | None,
) -> BrowseView:
    rows = library_rows(pages)
    return BrowseView(
        rows=rows,
        domains=taxonomy_view(years, rows, catalog),
        releases=releases_view(catalog.python_releases(), as_of=as_of),
        tags=catalog.tags(),
        python=python,
        discover=found,
        recent=recent,
    )


def _build(args: argparse.Namespace, today: date) -> int:
    projects = _projects(args)
    store = Store(args.data)
    series = store.daily_downloads(projects)
    if not series:
        print("ecopy: no hay datos para construir; correr `ecopy ingest`", file=sys.stderr)
        return 1
    for project in sorted(set(projects) - set(series)):
        print(f"ecopy: {project} no tiene datos; se omite", file=sys.stderr)
    # El mismo `as_of` para todos: un paquete sin descargas recientes no cierra antes su historia.
    as_of = max(max(days) for days in series.values())
    # Las cuotas solo tienen sentido con todo el catálogo.
    catalog = None if args.project else Catalog.load(args.catalog)
    years = _year_views(store, catalog, series, as_of) if catalog else []
    _warn_provisional(years)
    totals = store.pypi_daily_totals()
    stars = _library_stars(store, catalog) if catalog else {}
    pages = [
        library_view(
            project,
            days,
            as_of=as_of,
            totals=totals,
            catalog=catalog,
            stars=stars.get(project),
        )
        for project, days in sorted(series.items())
    ]
    labels = catalog.labels() if catalog else {}
    browse = (
        _browse(
            pages,
            years,
            catalog,
            as_of,
            _python(store, catalog, today),
            _discover_view(store, catalog, today),
            _recent_releases(store, catalog, series, as_of, today),
        )
        if catalog
        else None
    )
    render_site(
        pages,
        args.out,
        status=site_status(store.runs()),
        years=years,
        labels=labels,
        browse=browse,
        as_of=as_of,
    )
    print(f"sitio en {args.out}: {len(pages)} fichas y {len(years)} años")
    return 0


def _freeze(args: argparse.Namespace) -> int:
    catalog = Catalog.load(args.catalog)
    store = Store(args.data)
    totals = store.pypi_daily_totals()
    if not totals:
        print("ecopy: no hay datos para congelar; correr `ecopy ingest`", file=sys.stderr)
        return 1
    as_of = max(totals)
    pending = []
    for year in _closed_years(totals, as_of):
        frozen = store.frozen_year(year)
        if frozen is None or frozen.methodology_version < METHODOLOGY_VERSION:
            pending.append(year)
    missing = [year for year in pending if not catalog.top(year)]
    if missing:
        print(
            f"ecopy: falta el top 100 de {missing}; correr `ecopy catalog refresh`", file=sys.stderr
        )
        return 1
    if pending:
        series = store.daily_downloads(catalog.projects)
        inputs = YearInputs(series, totals, store.python_minor_monthly(), catalog)
        for year in pending:
            store.freeze_year(year_view(year, inputs, as_of=as_of))
    print(f"{len(pending)} años congelados: {pending}")
    return 0


def _catalog(args: argparse.Namespace, http: httpx.Client | None, now: datetime) -> int:
    with _client(http) as client:
        if args.action == "starts":
            projects = Catalog.load(args.catalog).projects
            series = Store(args.data).daily_downloads(projects)
            starts = refresh_series_start(args.catalog, PyPI(client), series)
            print(f"{len(starts)} series con inicio recortado")
            for project, day in starts.items():
                print(f"{project}\t{day}")
            return 0
        source = ClickPy(client)
        if args.action == "refresh":
            store = Store(args.data)
            current = now.astimezone(UTC).year
            frozen = [y for y in range(FIRST_RANKED_YEAR, current + 1) if store.frozen_year(y)]
            added = refresh_top100(args.catalog, source, now=now, frozen=frozen)
            print(f"top 100 actualizado; {len(added)} paquetes nuevos")
            for project in added:
                print(project)
            return 0
        projects = Catalog.load(args.catalog).projects
        missing = sorted(set(projects) - source.known_projects(projects))
    for project in missing:
        print(f"ecopy: {project} no tiene datos en ClickPy", file=sys.stderr)
    if not missing:
        print(f"{len(projects)} paquetes con datos en la fuente")
    return 1 if missing else 0


_MAX_WITHOUT_TOKEN = 50


def _stars(
    args: argparse.Namespace,
    http: httpx.Client | None,
    now: datetime,
    sleep: Callable[[float], None],
) -> int:
    catalog = Catalog.load(args.catalog)
    known = catalog.repos()
    unknown = sorted(set(args.repo or ()) - set(known))
    if unknown:
        print(f"ecopy: repos fuera del catálogo: {', '.join(unknown)}", file=sys.stderr)
        return 1
    token = os.environ.get("GITHUB_TOKEN") or None
    budget = args.budget
    if token is None:
        budget = min(budget, _MAX_WITHOUT_TOKEN)
        print(
            f"ecopy: sin GITHUB_TOKEN; máximo {_MAX_WITHOUT_TOKEN} consultas en esta corrida",
            file=sys.stderr,
        )
    with _client(http) as client:
        source = GitHub(
            client, token=token, budget=budget, sleep=sleep, deadline=args.max_minutes * 60
        )
        repos = args.repo or known
        if args.part:
            repos = [r for r in repos if star_part(r) == args.part]
        report = ingest_stars(repos, source, Store(args.data), now=now)
    print(
        f"{len(report.backfilled)} con historia completa, {len(report.updated)} actualizados, "
        f"{report.pending} pendientes, {report.requests} consultas"
    )
    if report.stopped:
        print(f"la corrida se detuvo ({report.stopped}): volver a correr para seguir")
    for repo, new in report.moved:
        print(f"ecopy: {repo} ahora es {new}; corregir catalog/repos.yaml", file=sys.stderr)
    for repo, detail in report.failed:
        print(f"ecopy: {repo} falló: {detail}", file=sys.stderr)
    return 0


DISCOVER_TIMEOUT = 30


def _discover(
    args: argparse.Namespace,
    http: httpx.Client | None,
    now: datetime,
    sleep: Callable[[float], None],
) -> int:
    """Corre todos los días y busca cada 7. Una falla aislada es un aviso; con la lista de 10
    días o más, el paso falla (en Actions sigue y pone en rojo el job `report`)."""
    catalog = Catalog.load(args.catalog)
    store = Store(args.data)
    if args.prune:
        return _prune(store, catalog.excluded_repos(), now)
    runs = store.discover_runs()
    if not args.force and not discover.due(runs, now):
        last = discover.last_search(runs)
        print(f"discover: la última búsqueda es del {last:%Y-%m-%d}; no hace falta otra")
        return 0
    token = os.environ.get("GITHUB_TOKEN") or None
    if token is None:
        print("ecopy: discover necesita GITHUB_TOKEN (la búsqueda usa su cuota)", file=sys.stderr)
        return 1
    with _client(http, DISCOVER_TIMEOUT) as client:
        source = GitHub(client, token=token, sleep=sleep, deadline=args.max_minutes * 60)
        report = ingest_discover(
            source, store, excluded=catalog.excluded_repos(), now=now, max_pages=args.max_pages
        )
    if report.status == "ok":
        print(
            f"discover: {report.chosen} repos de {report.candidates} candidatos, "
            f"{report.pages} páginas, {report.new_rows} filas nuevas"
        )
    else:
        _print_problems(report.problems)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print("::warning title=Descubrir::la búsqueda falló; queda la lista anterior")
    days = discover.days_without_list(store.discover_runs(), now)
    if days is not None and days >= discover.DISCOVER_STALE_AFTER:
        print(f"ecopy: discover sin una búsqueda buena hace {days} días", file=sys.stderr)
        return 1
    return 0


def _prune(store: Store, excluded: frozenset[int], now: datetime) -> int:
    """Saca de la lista los repos excluidos, sin consultar a GitHub, y lo deja registrado."""
    snapshot = store.discover_snapshot()
    if snapshot is None:
        print("discover: no hay lista para podar")
        return 0
    kept = tuple(repo for repo in snapshot.repos if repo.repo_id not in excluded)
    removed = len(snapshot.repos) - len(kept)
    if removed:
        store.write_discover_snapshot(replace(snapshot, repos=kept))
    captured = now.astimezone(UTC)
    store.record_discover_run(
        DiscoverReport(
            id=f"{captured:%Y%m%dT%H%M%SZ}",
            captured_at=captured,
            kind="prune",
            status="ok",
            requests=0,
            pages=0,
            candidates=len(snapshot.repos),
            dropped={"excluded": removed} if removed else {},
            chosen=len(kept),
            new_rows=0,
            problems=(),
        )
    )
    print(f"discover: {removed} repos sacados de la lista")
    return 0


def _serve(args: argparse.Namespace) -> int:
    with make_server(args.out, args.port) as server:
        print(f"http://127.0.0.1:{server.server_address[1]}/en/ (Ctrl+C para salir)")
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ecopy")
    parser.add_argument("--version", action="version", version=f"ecopy {version('ecopy')}")
    commands = parser.add_subparsers(dest="command", required=True)

    def data_options(command: argparse.ArgumentParser) -> None:
        command.add_argument("--project", action="append", help="por defecto, todo el catálogo")
        command.add_argument("--catalog", type=Path, default=Path("catalog"))
        command.add_argument("--data", type=Path, default=Path("data"))

    ingest_command = commands.add_parser(
        "ingest", help="trae descargas (ClickPy), PEPs y ciclos, y versiones recientes (PyPI)"
    )
    data_options(ingest_command)
    ingest_command.add_argument("--reobserve-days", type=int, default=REOBSERVE_DAYS)
    ingest_command.add_argument(
        "--only",
        choices=["reference", "releases"],
        help=(
            "reference: solo PEPs y ciclos de Python; releases: solo versiones recientes de "
            "PyPI. Sin ClickPy ni registro de corrida del sitio"
        ),
    )

    data_options(commands.add_parser("validate", help="revisa los últimos días guardados"))

    build = commands.add_parser("build", help="genera el sitio estático")
    data_options(build)
    build.add_argument("--out", type=Path, default=Path("build/site"))

    freeze = commands.add_parser("freeze", help="congela los años cerrados que falten")
    freeze.add_argument("--catalog", type=Path, default=Path("catalog"))
    freeze.add_argument("--data", type=Path, default=Path("data"))

    stars = commands.add_parser("stars", help="trae la historia de estrellas de GitHub")
    stars.add_argument("--catalog", type=Path, default=Path("catalog"))
    stars.add_argument("--data", type=Path, default=Path("data"))
    stars.add_argument("--budget", type=int, default=4000, help="consultas máximas de la corrida")
    stars.add_argument("--repo", action="append", help="por defecto, todos los del catálogo")
    stars.add_argument(
        "--part",
        type=int,
        choices=(1, 2),
        help="solo la mitad 1 o 2 de los repos (dos corridas por semana); por defecto, todos",
    )
    stars.add_argument(
        "--max-minutes",
        type=float,
        default=25,
        help="al pasarlos se detiene y guarda; menor que el timeout del paso en Actions",
    )

    found = commands.add_parser("discover", help="busca repos nuevos de Python en GitHub")
    found.add_argument("--catalog", type=Path, default=Path("catalog"))
    found.add_argument("--data", type=Path, default=Path("data"))
    found.add_argument("--max-pages", type=int, default=5, help="páginas de 100 como máximo")
    found.add_argument(
        "--max-minutes",
        type=float,
        default=3,
        help="al pasarlos se detiene sin escribir; menor que el timeout del paso en Actions",
    )
    found.add_argument("--force", action="store_true", help="busca aunque la lista sea reciente")
    found.add_argument(
        "--prune", action="store_true", help="saca los excluidos de la lista, sin red"
    )

    catalog = commands.add_parser("catalog", help="mantiene el catálogo")
    catalog.add_argument("action", choices=["refresh", "check", "starts"])
    catalog.add_argument("--catalog", type=Path, default=Path("catalog"))
    catalog.add_argument(
        "--data", type=Path, default=Path("data"), help="para `starts` y `refresh`"
    )

    serve = commands.add_parser("serve", help="sirve el sitio en localhost con su CSP")
    serve.add_argument("--out", type=Path, default=Path("build/site"))
    serve.add_argument("--port", type=int, default=8000)
    return parser


def _utcnow() -> datetime:
    return datetime.now(UTC)


def main(
    argv: Sequence[str] | None = None,
    *,
    http: httpx.Client | None = None,
    now: Callable[[], datetime] = _utcnow,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "ingest":
            return _ingest(args, http, now())
        if args.command == "validate":
            return _validate(args, now())
        if args.command == "build":
            return _build(args, now().date())
        if args.command == "freeze":
            return _freeze(args)
        if args.command == "stars":
            return _stars(args, http, now(), sleep)
        if args.command == "discover":
            return _discover(args, http, now(), sleep)
        if args.command == "catalog":
            return _catalog(args, http, now())
        return _serve(args)
    except (
        SourceError,
        ImmutabilityError,
        CatalogError,
        FileNotFoundError,
    ) as error:
        print(f"ecopy: {error}", file=sys.stderr)
        return 1
