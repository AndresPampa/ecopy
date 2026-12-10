"""Store de la Etapa 8c: versiones de las librerías del catálogo y registro de sus corridas."""

import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ecopy.models import PackageRelease, PackageReleaseBatch, PackageReleasesReport, Run
from ecopy.store import ImmutabilityError, Store

CAPTURED = datetime(2026, 12, 10, 18, 0, tzinfo=UTC)


def run(id="20261210T180000Z-releases", days_later=0, acquisition="observed") -> Run:
    return Run(id, CAPTURED + timedelta(days=days_later), acquisition)


def release(project="requests", version="2.33.0", status="available", hour=10):
    return PackageRelease(project, version, datetime(2026, 12, 8, hour, 1, 2, 345678, UTC), status)


def batch(*rows: PackageRelease) -> PackageReleaseBatch:
    return PackageReleaseBatch("pypi", rows)


def test_releases_are_read_back_by_project_and_version(tmp_path):
    store = Store(tmp_path)

    store.append(batch(release(), release("flask", "3.2.0", None)), run())

    assert store.package_releases() == {
        ("flask", "3.2.0"): release("flask", "3.2.0", None),
        ("requests", "2.33.0"): release(),
    }


def test_the_latest_capture_wins_and_untouched_keys_stay(tmp_path):
    store = Store(tmp_path)
    store.append(batch(release(), release("flask", "3.2.0")), run())

    result = store.append(batch(release(status="yanked")), run("20261211T180000Z-releases", 1))

    assert (result.new_rows, result.revised_rows) == (0, 1)
    assert store.package_releases()[("requests", "2.33.0")].status == "yanked"
    assert store.package_releases()[("flask", "3.2.0")].status == "available"


def test_the_same_rows_again_write_nothing(tmp_path):
    store = Store(tmp_path)
    store.append(batch(release(), release("flask", "3.2.0", None)), run())

    again = store.append(
        batch(release(), release("flask", "3.2.0", None)), run("20261211T180000Z-releases", 1)
    )

    assert again.paths == [] and (again.new_rows, again.revised_rows) == (0, 0)


def test_the_file_goes_under_pypi_releases_in_the_capture_year(tmp_path):
    [path] = Store(tmp_path).append(batch(release()), run()).paths

    assert path.relative_to(tmp_path).as_posix() == (
        "raw/pypi/releases/year=2026/20261210T180000Z-releases.parquet"
    )


def test_repeating_a_run_id_fails(tmp_path):
    store = Store(tmp_path)
    store.append(batch(release()), run())

    with pytest.raises(ImmutabilityError):
        store.append(batch(release("flask", "3.2.0")), run())


def test_the_schema_is_fixed_and_carries_no_personal_data(tmp_path):
    [path] = Store(tmp_path).append(batch(release()), run()).paths

    schema = pq.read_schema(path).remove_metadata()
    assert schema.names == [
        "project",
        "version",
        "uploaded_at",
        "status",
        "source",
        "acquisition",
        "captured_at",
        "ingestion_run_id",
    ]
    assert schema.field("uploaded_at").type == pa.timestamp("us", tz="UTC")
    assert schema.field("status").type == pa.string()
    forbidden = ("author", "email", "maintainer", "description")
    assert not [name for name in schema.names if any(word in name for word in forbidden)]


def test_projects_with_rows_are_known_without_loading_versions(tmp_path):
    store = Store(tmp_path)
    assert store.package_release_projects() == set()

    store.append(batch(release(), release("flask", "3.2.0")), run())

    assert store.package_release_projects() == {"requests", "flask"}


def test_upload_time_round_trips_in_utc_whatever_the_local_zone(tmp_path):
    Store(tmp_path).append(batch(release(hour=23)), run())
    script = (
        "import sys; from pathlib import Path; from ecopy.store import Store;"
        "row = Store(Path(sys.argv[1])).package_releases()[('requests', '2.33.0')];"
        "print(row.uploaded_at.isoformat(), row.uploaded_at.date())"
    )
    env = {**os.environ, "TZ": "America/Argentina/Buenos_Aires"}

    out = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)], env=env, capture_output=True, text=True
    )

    assert out.stdout.split() == ["2026-12-08T23:01:02.345678+00:00", "2026-12-08"]


def test_a_reread_row_compares_equal_so_nothing_is_rewritten(tmp_path):
    store = Store(tmp_path)
    store.append(batch(release(hour=23)), run())

    assert store.package_releases()[("requests", "2.33.0")] == release(hour=23)


def report(id="20261210T180000Z", status="ok") -> PackageReleasesReport:
    return PackageReleasesReport(
        id=id,
        captured_at=CAPTURED,
        status=status,
        projects=500,
        failed=(("gone", "not_found"),),
        skipped=("zzz",),
        status_checked=210,
        status_failed=1,
        new_versions=12,
        yanked=1,
        removed=0,
        invalid_versions=0,
        requests=711,
        seconds=150.5,
        problems=(),
    )


def test_runs_are_recorded_apart_and_read_back(tmp_path):
    store = Store(tmp_path)

    store.record_package_releases_run(report())
    store.record_package_releases_run(report("20261211T180000Z", "partial"))

    assert (tmp_path / "runs" / "releases" / "20261210T180000Z.json").exists()
    assert store.package_releases_runs() == (report(), report("20261211T180000Z", "partial"))
    assert store.runs() == ()


def test_a_run_record_is_never_rewritten(tmp_path):
    store = Store(tmp_path)
    store.record_package_releases_run(report())

    with pytest.raises(ImmutabilityError):
        store.record_package_releases_run(report())


def test_no_runs_is_empty(tmp_path):
    assert Store(tmp_path).package_releases_runs() == ()
    assert Store(tmp_path).package_releases() == {}
