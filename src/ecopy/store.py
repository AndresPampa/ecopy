"""Store append-only de Parquet: nunca reescribe y lee resolviendo correcciones.

Una excepción, a propósito: la instantánea de Descubrir (`discover/latest.json`, fuera de
`raw/`) se reemplaza entera en cada búsqueda buena. Guarda texto de terceros y un pedido de
retiro tiene que poder sacarlo de `HEAD`; los números de esos repos sí van append-only en
`discover_stars`.
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from ecopy import discover
from ecopy.models import (
    AppendResult,
    Batch,
    DailySeries,
    DatasetCounts,
    DiscoveredRepo,
    DiscoverReport,
    DiscoverSnapshot,
    DiscoverStarsBatch,
    DownloadBatch,
    PackageRelease,
    PackageReleaseBatch,
    PackageReleasesReport,
    Pep,
    PepBatch,
    Problem,
    PypiTotalsBatch,
    PythonCycle,
    PythonCycleBatch,
    PythonMinorBatch,
    ReferenceReport,
    Run,
    RunReport,
    SourceOutcome,
    StarsReport,
    StarTotalsBatch,
    StarWeeksBatch,
    YearView,
)


class ImmutabilityError(Exception):
    """Se intentó escribir sobre un archivo existente: el store nunca reescribe."""


class InvalidSnapshot(ValueError):
    """`discover/latest.json` no tiene la forma esperada (p. ej., se editó a mano)."""


def _same(value):
    return value


@dataclass(frozen=True)
class _Column:
    name: str
    type: pa.DataType
    read: Callable
    select: str = ""
    """Expresión SQL de lectura; vacía, la columna tal cual."""
    restore: Callable = _same
    """Arma el valor de Python a partir de lo que devuelve `select`."""

    @property
    def selected(self) -> str:
        return self.select or self.name


@dataclass(frozen=True)
class _Dataset:
    name: str
    key: tuple[_Column, ...]
    partition: Callable[[object], int]
    """Año del registro."""
    value: str = "downloads"

    def key_of(self, row: object) -> tuple:
        return tuple(column.read(row) for column in self.key)

    @property
    def key_names(self) -> str:
        return ", ".join(column.name for column in self.key)


def _attr(name: str) -> Callable:
    return lambda row: getattr(row, name)


_DATASETS: dict[type, _Dataset] = {
    DownloadBatch: _Dataset(
        "downloads_daily",
        (
            _Column("project", pa.string(), _attr("project")),
            _Column("date", pa.date32(), _attr("date")),
        ),
        lambda row: row.date.year,
    ),
    PypiTotalsBatch: _Dataset(
        "pypi_total_daily",
        (_Column("date", pa.date32(), _attr("date")),),
        lambda row: row.date.year,
    ),
    PythonMinorBatch: _Dataset(
        "python_minor_monthly",
        (
            _Column("month", pa.date32(), _attr("month")),
            _Column("python_minor", pa.string(), _attr("python_minor")),
        ),
        lambda row: row.month.year,
    ),
    StarWeeksBatch: _Dataset(
        "star_weeks",
        (
            _Column("repo", pa.string(), _attr("repo")),
            _Column("week", pa.date32(), _attr("week")),
        ),
        lambda row: row.week.year,
        "stars",
    ),
    StarTotalsBatch: _Dataset(
        "star_totals",
        (
            _Column("repo", pa.string(), _attr("repo")),
            _Column("date", pa.date32(), _attr("date")),
        ),
        lambda row: row.date.year,
        "stars",
    ),
    DiscoverStarsBatch: _Dataset(
        "discover_stars",
        (
            _Column("repo_id", pa.int64(), _attr("repo_id")),
            _Column("date", pa.date32(), _attr("date")),
        ),
        lambda row: row.date.year,
        "stars",
    ),
}


@dataclass(frozen=True)
class _Snapshot:
    """Filas sin fecha propia (PEPs, ciclos de Python): la versión vigente se busca en todas las
    particiones y cada archivo va en la del año de su captura."""

    name: str
    row: type
    key: tuple[_Column, ...]
    values: tuple[_Column, ...]

    @property
    def columns(self) -> tuple[_Column, ...]:
        return (*self.key, *self.values)

    def key_of(self, row: object) -> tuple:
        return tuple(column.read(row) for column in self.key)


def _columns(types: dict[str, pa.DataType]) -> tuple[_Column, ...]:
    return tuple(_Column(name, type_, _attr(name)) for name, type_ in types.items())


_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _from_epoch_us(value: int) -> datetime:
    return _EPOCH + timedelta(microseconds=value)


_UPLOADED_AT = _Column(
    "uploaded_at",
    pa.timestamp("us", tz="UTC"),
    _attr("uploaded_at"),
    # DuckDB no devuelve TIMESTAMPTZ sin `pytz`: se lee como entero y se arma en UTC.
    select="epoch_us(uploaded_at)",
    restore=_from_epoch_us,
)


_SNAPSHOTS: dict[type, _Snapshot] = {
    PepBatch: _Snapshot(
        "peps",
        Pep,
        _columns({"number": pa.int64()}),
        _columns(
            {
                "title": pa.string(),
                "status": pa.string(),
                "type": pa.string(),
                "python_versions": pa.string(),
            },
        ),
    ),
    PythonCycleBatch: _Snapshot(
        "python_cycles",
        PythonCycle,
        _columns({"version": pa.string()}),
        _columns(
            {
                "released": pa.date32(),
                "bugfix_until": pa.date32(),
                "eol": pa.date32(),
                "latest": pa.string(),
                "latest_date": pa.date32(),
                "latest_url": pa.string(),
            },
        ),
    ),
    PackageReleaseBatch: _Snapshot(
        "releases",
        PackageRelease,
        _columns({"project": pa.string(), "version": pa.string()}),
        (_UPLOADED_AT, *_columns({"status": pa.string()})),
    ),
}


def _write_new(table: pa.Table, path: Path) -> None:
    """Escritura atómica que no puede pisar: `link` falla si el destino ya existe."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        pq.write_table(table, temporary, compression="zstd", compression_level=9)
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise ImmutabilityError(f"ya existe: {path}") from error
    finally:
        temporary.unlink(missing_ok=True)


def _write_text_new(path: Path, text: str) -> None:
    """Escritura atómica de texto que no puede pisar un archivo existente."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise ImmutabilityError(f"ya existe: {path}") from error
    finally:
        temporary.unlink(missing_ok=True)


def _table(dataset: _Dataset, rows: Sequence, source: str, run: Run) -> pa.Table:
    columns = {c.name: pa.array([c.read(r) for r in rows], c.type) for c in dataset.key}
    size = len(rows)
    return pa.table(
        {
            **columns,
            dataset.value: pa.array([getattr(r, dataset.value) for r in rows], pa.int64()),
            "source": pa.array([source] * size, pa.string()),
            "acquisition": pa.array([run.acquisition] * size, pa.string()),
            "captured_at": pa.array([run.captured_at] * size, pa.timestamp("us", tz="UTC")),
            "ingestion_run_id": pa.array([run.id] * size, pa.string()),
        }
    )


def _report_from(data: dict) -> RunReport:
    return RunReport(
        id=data["id"],
        captured_at=datetime.fromisoformat(data["captured_at"]),
        status=data["status"],
        problems=tuple(Problem(**problem) for problem in data["problems"]),
        datasets={name: DatasetCounts(**counts) for name, counts in data["datasets"].items()},
        last_day=date.fromisoformat(data["last_day"]) if data["last_day"] else None,
    )


def _reference_from(data: dict) -> ReferenceReport:
    return ReferenceReport(
        id=data["id"],
        captured_at=datetime.fromisoformat(data["captured_at"]),
        sources={
            name: SourceOutcome(
                status=outcome["status"],
                problems=tuple(Problem(**problem) for problem in outcome["problems"]),
                new_rows=outcome["new_rows"],
                revised_rows=outcome["revised_rows"],
            )
            for name, outcome in data["sources"].items()
        },
    )


_SNAPSHOT_KEYS = {"captured_at", "run_id", "source", "query", "repos"}
_REPO_KEYS = {"repo_id", "full_name", "description", "created_at", "license", "topics", "stars"}


def _snapshot_json(snapshot: DiscoverSnapshot) -> str:
    data = {
        "captured_at": snapshot.captured_at.isoformat(),
        "run_id": snapshot.run_id,
        "source": snapshot.source,
        "query": snapshot.query,
        "repos": [
            {
                "repo_id": repo.repo_id,
                "full_name": repo.full_name,
                "description": repo.description,
                "created_at": repo.created_at.isoformat(),
                "license": repo.license,
                "topics": list(repo.topics),
                "stars": repo.stars,
            }
            for repo in snapshot.repos
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def _exact(value, kind: type):
    if type(value) is not kind:
        raise InvalidSnapshot(f"se esperaba {kind.__name__}, llegó {type(value).__name__}")
    return value


def _maybe(value, kind: type):
    return None if value is None else _exact(value, kind)


def _aware(text) -> datetime:
    try:
        moment = datetime.fromisoformat(_exact(text, str))
    except ValueError as error:
        raise InvalidSnapshot(f"fecha inválida: {text!r}") from error
    if moment.tzinfo is None:
        raise InvalidSnapshot(f"fecha sin zona horaria: {text!r}")
    return moment


def _keys(data, expected: set[str]) -> dict:
    if set(_exact(data, dict)) != expected:
        raise InvalidSnapshot(f"claves inesperadas: {sorted(set(data) ^ expected)}")
    return data


def _repo_from(data) -> DiscoveredRepo:
    data = _keys(data, _REPO_KEYS)
    stored = DiscoveredRepo(
        repo_id=_exact(data["repo_id"], int),
        full_name=_exact(data["full_name"], str),
        description=_maybe(data["description"], str),
        created_at=_aware(data["created_at"]),
        license=_maybe(data["license"], str),
        topics=tuple(_exact(topic, str) for topic in _exact(data["topics"], list)),
        stars=_exact(data["stars"], int),
    )
    cleaned = discover.clean_repo(stored)
    if cleaned is None:
        raise InvalidSnapshot(f"nombre de repo inválido: {stored.full_name!r}")
    return cleaned


def _snapshot_from(text: str) -> DiscoverSnapshot:
    try:
        data = json.loads(text)
    except ValueError as error:
        raise InvalidSnapshot("no es JSON") from error
    data = _keys(data, _SNAPSHOT_KEYS)
    if data["source"] != "github":
        raise InvalidSnapshot(f"fuente inesperada: {data['source']!r}")
    return DiscoverSnapshot(
        captured_at=_aware(data["captured_at"]),
        run_id=_exact(data["run_id"], str),
        source="github",
        query=_exact(data["query"], str),
        repos=tuple(_repo_from(repo) for repo in _exact(data["repos"], list)),
    )


def _discover_report_from(data: dict) -> DiscoverReport:
    return DiscoverReport(
        **{
            **data,
            "captured_at": datetime.fromisoformat(data["captured_at"]),
            "problems": tuple(Problem(**problem) for problem in data["problems"]),
        }
    )


def _package_releases_report_from(data: dict) -> PackageReleasesReport:
    return PackageReleasesReport(
        **{
            **data,
            "captured_at": datetime.fromisoformat(data["captured_at"]),
            "failed": tuple((project, code) for project, code in data["failed"]),
            "skipped": tuple(data["skipped"]),
            "problems": tuple(Problem(**problem) for problem in data["problems"]),
        }
    )


class Store:
    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def append(self, batch: Batch, run: Run) -> AppendResult:
        """Escribe solo las filas nuevas o distintas de la versión vigente, un archivo por año."""
        if type(batch) in _SNAPSHOTS:
            return self._append_snapshot(_SNAPSHOTS[type(batch)], batch, run)
        dataset = _DATASETS[type(batch)]
        if list(self._root.glob(f"raw/*/{dataset.name}/year=*/{run.id}.parquet")):
            raise ImmutabilityError(f"la corrida {run.id} ya escribió {dataset.name}")
        current = self._current(dataset, {dataset.partition(r) for r in batch.rows})
        by_year: dict[int, list] = defaultdict(list)
        new_rows = revised_rows = 0
        for row in sorted(batch.rows, key=dataset.key_of):
            known = current.get(dataset.key_of(row))
            if known == getattr(row, dataset.value):
                continue
            new_rows += known is None
            revised_rows += known is not None
            by_year[dataset.partition(row)].append(row)
        directory = self._root / "raw" / batch.source / dataset.name
        paths = []
        for year, rows in sorted(by_year.items()):
            path = directory / f"year={year}" / f"{run.id}.parquet"
            _write_new(_table(dataset, rows, batch.source, run), path)
            paths.append(path)
        return AppendResult(paths, new_rows, revised_rows)

    def _append_snapshot(self, snapshot: _Snapshot, batch: Batch, run: Run) -> AppendResult:
        if list(self._root.glob(f"raw/*/{snapshot.name}/year=*/{run.id}.parquet")):
            raise ImmutabilityError(f"la corrida {run.id} ya escribió {snapshot.name}")
        current = self._snapshot_rows(snapshot)
        rows = []
        new_rows = revised_rows = 0
        for row in sorted(batch.rows, key=snapshot.key_of):
            known = current.get(snapshot.key_of(row))
            if known == row:
                continue
            new_rows += known is None
            revised_rows += known is not None
            rows.append(row)
        if not rows:
            return AppendResult([], 0, 0)
        directory = self._root / "raw" / batch.source / snapshot.name
        path = directory / f"year={run.captured_at.year}" / f"{run.id}.parquet"
        size = len(rows)
        table = pa.table(
            {
                **{c.name: pa.array([c.read(r) for r in rows], c.type) for c in snapshot.columns},
                "source": pa.array([batch.source] * size, pa.string()),
                "acquisition": pa.array([run.acquisition] * size, pa.string()),
                "captured_at": pa.array([run.captured_at] * size, pa.timestamp("us", tz="UTC")),
                "ingestion_run_id": pa.array([run.id] * size, pa.string()),
            }
        )
        _write_new(table, path)
        return AppendResult([path], new_rows, revised_rows)

    def _snapshot_rows(self, snapshot: _Snapshot) -> dict[tuple, object]:
        """Filas vigentes: por cada clave gana la captura más reciente."""
        files = sorted(str(f) for f in self._root.glob(f"raw/*/{snapshot.name}/year=*/*.parquet"))
        if not files:
            return {}
        keys = ", ".join(c.name for c in snapshot.key)
        names = ", ".join(c.selected for c in snapshot.columns)
        rows = (
            duckdb.connect(":memory:")
            .execute(
                f"""SELECT {names} FROM read_parquet(?)
                    QUALIFY row_number() OVER (
                        PARTITION BY {keys} ORDER BY captured_at DESC, ingestion_run_id DESC
                    ) = 1
                    ORDER BY {keys}""",
                [files],
            )
            .fetchall()
        )
        restores = [c.restore for c in snapshot.columns]
        found = (snapshot.row(*(f(v) for f, v in zip(restores, row, strict=True))) for row in rows)
        return {snapshot.key_of(row): row for row in found}

    def peps(self) -> dict[int, Pep]:
        """PEPs vigentes por número."""
        return {key[0]: row for key, row in self._snapshot_rows(_SNAPSHOTS[PepBatch]).items()}

    def python_cycles(self) -> dict[str, PythonCycle]:
        """Ciclos de Python vigentes por versión menor."""
        snapshot = _SNAPSHOTS[PythonCycleBatch]
        return {key[0]: row for key, row in self._snapshot_rows(snapshot).items()}

    def package_releases(self) -> dict[tuple[str, str], PackageRelease]:
        """Versiones vigentes de las librerías del catálogo, por (librería, versión)."""
        return self._snapshot_rows(_SNAPSHOTS[PackageReleaseBatch])

    def package_release_projects(self) -> set[str]:
        """Librerías que ya tienen versiones guardadas: la próxima captura de las demás es
        `backfill`."""
        name = _SNAPSHOTS[PackageReleaseBatch].name
        files = sorted(str(f) for f in self._root.glob(f"raw/*/{name}/year=*/*.parquet"))
        if not files:
            return set()
        rows = duckdb.connect(":memory:").execute(
            "SELECT DISTINCT project FROM read_parquet(?)", [files]
        )
        return {project for (project,) in rows.fetchall()}

    def record_package_releases_run(self, report: PackageReleasesReport) -> None:
        """En su propio directorio: `runs()` lee cada `runs/*.json` como corrida de descargas."""
        text = json.dumps(asdict(report), default=str, indent=1) + "\n"
        _write_text_new(self._root / "runs" / "releases" / f"{report.id}.json", text)

    def package_releases_runs(self) -> tuple[PackageReleasesReport, ...]:
        """Corridas de versiones recientes, de la más vieja a la más nueva."""
        return tuple(
            _package_releases_report_from(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted((self._root / "runs" / "releases").glob("*.json"))
        )

    def _files(self, dataset: _Dataset, years: set[int] | None = None) -> list[str]:
        found = self._root.glob(f"raw/*/{dataset.name}/year=*/*.parquet")
        return sorted(
            str(f) for f in found if years is None or int(f.parent.name.split("=")[1]) in years
        )

    def _latest(
        self, dataset: _Dataset, files: list[str], where: str = "", params: Sequence = ()
    ) -> list[tuple]:
        """Filas vigentes: por cada clave gana la captura más reciente."""
        if not files:
            return []
        keys = dataset.key_names
        return (
            duckdb.connect(":memory:")
            .execute(
                f"""SELECT {keys}, {dataset.value} FROM read_parquet(?) {where}
                    QUALIFY row_number() OVER (
                        PARTITION BY {keys} ORDER BY captured_at DESC, ingestion_run_id DESC
                    ) = 1
                    ORDER BY {keys}""",
                [files, *params],
            )
            .fetchall()
        )

    def _current(self, dataset: _Dataset, years: set[int]) -> dict[tuple, int]:
        rows = self._latest(dataset, self._files(dataset, years))
        return {tuple(row[:-1]): row[-1] for row in rows}

    def daily_downloads(self, projects: Sequence[str]) -> dict[str, DailySeries]:
        dataset = _DATASETS[DownloadBatch]
        rows = self._latest(
            dataset, self._files(dataset), "WHERE list_contains(?, project)", [list(projects)]
        )
        series: dict[str, dict] = {}
        for project, day, downloads in rows:
            series.setdefault(project, {})[day] = downloads
        return series

    def pypi_daily_totals(self) -> DailySeries:
        dataset = _DATASETS[PypiTotalsBatch]
        return dict(self._latest(dataset, self._files(dataset)))

    def python_minor_monthly(self) -> dict[date, dict[str, int]]:
        dataset = _DATASETS[PythonMinorBatch]
        months: dict[date, dict[str, int]] = {}
        for month, minor, downloads in self._latest(dataset, self._files(dataset)):
            months.setdefault(month, {})[minor] = downloads
        return months

    def _by_repo(self, kind: type, repos: Sequence[str]) -> dict[str, dict[date, int]]:
        dataset = _DATASETS[kind]
        rows = self._latest(
            dataset, self._files(dataset), "WHERE list_contains(?, repo)", [list(repos)]
        )
        found: dict[str, dict[date, int]] = {}
        for repo, day, stars in rows:
            found.setdefault(repo, {})[day] = stars
        return found

    def star_weeks(self, repos: Sequence[str]) -> dict[str, dict[date, int]]:
        """Estrellas netas por semana de cada repo."""
        return self._by_repo(StarWeeksBatch, repos)

    def star_totals(self, repos: Sequence[str]) -> dict[str, dict[date, int]]:
        """`stargazers_count` por día de corrida de cada repo."""
        return self._by_repo(StarTotalsBatch, repos)

    def discover_stars(self) -> dict[int, dict[date, int]]:
        """Estrellas de los repos elegidos para Descubrir, por `repo_id` y día de búsqueda."""
        dataset = _DATASETS[DiscoverStarsBatch]
        by_repo: dict[int, dict[date, int]] = defaultdict(dict)
        for repo_id, day, stars in self._latest(dataset, self._files(dataset)):
            by_repo[repo_id][day] = stars
        return dict(by_repo)

    def backfilled_repos(self) -> set[str]:
        """Repos cuya historia completa ya se guardó."""
        files = self._files(_DATASETS[StarWeeksBatch])
        if not files:
            return set()
        rows = duckdb.connect(":memory:").execute(
            "SELECT DISTINCT repo FROM read_parquet(?) WHERE acquisition = 'backfill'", [files]
        )
        return {repo for (repo,) in rows.fetchall()}

    def record_stars_run(self, report: StarsReport) -> None:
        """Va en su propio directorio: `site_status` solo mira las corridas de descargas."""
        text = json.dumps(asdict(report), default=str, indent=1) + "\n"
        _write_text_new(self._root / "runs" / "stars" / f"{report.id}.json", text)

    def record_reference_run(self, report: ReferenceReport) -> None:
        """En su propio directorio: `runs()` lee cada `runs/*.json` como corrida de descargas."""
        text = json.dumps(asdict(report), default=str, indent=1) + "\n"
        _write_text_new(self._root / "runs" / "reference" / f"{report.id}.json", text)

    def reference_runs(self) -> tuple[ReferenceReport, ...]:
        """Corridas de referencia, de la más vieja a la más nueva."""
        return tuple(
            _reference_from(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted((self._root / "runs" / "reference").glob("*.json"))
        )

    @property
    def _discover_path(self) -> Path:
        return self._root / "discover" / "latest.json"

    def write_discover_snapshot(self, snapshot: DiscoverSnapshot) -> Path:
        """Reemplaza la instantánea entera, de forma atómica (`os.replace`). Nunca bajo `raw/`."""
        path = self._discover_path
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.tmp")
        try:
            temporary.write_text(_snapshot_json(snapshot), encoding="utf-8")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return path

    def discover_snapshot(self) -> DiscoverSnapshot | None:
        """La instantánea vigente, validada y limpia otra vez; None si no hay.

        Lanza `InvalidSnapshot` si el archivo no tiene la forma esperada.
        """
        try:
            text = self._discover_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        return _snapshot_from(text)

    def record_discover_run(self, report: DiscoverReport) -> None:
        """En su propio directorio, como las corridas de estrellas y de referencia."""
        text = json.dumps(asdict(report), default=str, indent=1) + "\n"
        _write_text_new(self._root / "runs" / "discover" / f"{report.id}.json", text)

    def discover_runs(self) -> tuple[DiscoverReport, ...]:
        """Corridas de Descubrir, de la más vieja a la más nueva."""
        return tuple(
            _discover_report_from(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted((self._root / "runs" / "discover").glob("*.json"))
        )

    def record_run(self, report: RunReport) -> None:
        """Guarda el registro de una ejecución; igual que los datos, no se reescribe."""
        text = json.dumps(asdict(report), default=str, indent=1) + "\n"
        _write_text_new(self._root / "runs" / f"{report.id}.json", text)

    def freeze_year(self, view: YearView) -> Path:
        """Fija la vista de un año cerrado. Una metodología nueva es un archivo nuevo."""
        name = f"year={view.year}/methodology={view.methodology_version}.json"
        path = self._root / "frozen" / name
        _write_text_new(path, view.model_dump_json(indent=1) + "\n")
        return path

    def frozen_year(self, year: int) -> YearView | None:
        """La vista congelada de un año, en su metodología más alta; None si no hay."""
        files = (self._root / "frozen" / f"year={year}").glob("methodology=*.json")
        newest = max(files, key=lambda f: int(f.stem.split("=")[1]), default=None)
        if newest is None:
            return None
        return YearView.model_validate_json(newest.read_text(encoding="utf-8"))

    def runs(self) -> tuple[RunReport, ...]:
        """Registros de las ejecuciones, de la más vieja a la más nueva."""
        return tuple(
            _report_from(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted((self._root / "runs").glob("*.json"))
        )

    def last_days(self) -> dict[str, date]:
        """Último día con datos de cada paquete, sin cargar las series."""
        files = self._files(_DATASETS[DownloadBatch])
        if not files:
            return {}
        rows = duckdb.connect(":memory:").execute(
            "SELECT project, max(date) FROM read_parquet(?) GROUP BY project", [files]
        )
        return dict(rows.fetchall())
