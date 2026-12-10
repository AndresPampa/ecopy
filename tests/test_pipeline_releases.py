"""Ingesta de versiones recientes (Etapa 8c): feed por librería, estado de las de la ventana."""

from datetime import UTC, datetime, timedelta

import pytest

from ecopy.models import FeedEntry, PackageRelease, PackageReleaseBatch, Run
from ecopy.pipeline import (
    RELEASES_STALE_AFTER,
    ingest_releases,
    last_good_releases,
    stale_releases,
)
from ecopy.releases import latest, recent
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.sources.pypi import ProjectNotFound
from ecopy.store import Store

NOW = datetime(2026, 12, 10, 18, 0, tzinfo=UTC)


def at(day: int, hour: int = 10) -> datetime:
    return datetime(2026, 12, day, hour, tzinfo=UTC)


class FakePyPI:
    """Feeds y estados por librería; una excepción en lugar del valor se lanza."""

    def __init__(self, feeds=None, statuses=None):
        self.feeds = feeds or {}
        self.statuses = statuses or {}
        self.requests = 0
        self.invalid_versions = 0
        self.asked_feeds: list[str] = []
        self.asked_status: list[tuple[str, str]] = []

    def releases_feed(self, project):
        self.requests += 1
        self.asked_feeds.append(project)
        found = self.feeds.get(project, ())
        if isinstance(found, Exception):
            raise found
        return tuple(FeedEntry(v, t) for v, t in found)

    def version_status(self, project, version):
        self.requests += 1
        self.asked_status.append((project, version))
        found = self.statuses.get((project, version), "available")
        if isinstance(found, Exception):
            raise found
        return found


def ingest(source, store, projects, now=NOW, **kwargs):
    return ingest_releases(source, store, projects, now=now, **kwargs)


def rows_of(tmp_path):
    import duckdb

    files = [str(p) for p in sorted(tmp_path.glob("raw/pypi/releases/year=*/*.parquet"))]
    if not files:
        return []
    return (
        duckdb.connect()
        .execute(
            "SELECT project, version, status, acquisition, ingestion_run_id "
            "FROM read_parquet(?) ORDER BY ingestion_run_id, project, version",
            [files],
        )
        .fetchall()
    )


def test_the_first_run_is_backfill_and_checks_only_versions_in_the_window(tmp_path):
    store = Store(tmp_path)
    source = FakePyPI(
        {"flask": [("3.2.0", at(8)), ("3.1.0", at(1)), ("3.0.0", at(1) - timedelta(days=90))]}
    )

    report = ingest(source, store, ["flask"])

    assert report.status == "ok"
    assert source.asked_status == [("flask", "3.2.0")]
    assert rows_of(tmp_path) == [
        ("flask", "3.0.0", None, "backfill", "20261210T180000Z-releases-backfill"),
        ("flask", "3.1.0", None, "backfill", "20261210T180000Z-releases-backfill"),
        ("flask", "3.2.0", "available", "backfill", "20261210T180000Z-releases-backfill"),
    ]
    assert (report.new_versions, report.status_checked, report.projects) == (3, 1, 1)
    assert (tmp_path / "runs" / "releases" / "20261210T180000Z.json").exists()
    assert store.runs() == ()


def test_a_second_run_without_changes_writes_nothing(tmp_path):
    store = Store(tmp_path)
    feeds = {"flask": [("3.2.0", at(8)), ("3.1.0", at(1))]}
    ingest(FakePyPI(feeds), store, ["flask"])
    before = rows_of(tmp_path)

    report = ingest(FakePyPI(feeds), store, ["flask"], now=NOW + timedelta(days=1))

    assert rows_of(tmp_path) == before
    assert (report.status, report.new_versions) == ("ok", 0)


def test_new_versions_of_a_known_library_are_observed(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"flask": [("3.1.0", at(1))]}), store, ["flask"])

    ingest(
        FakePyPI({"flask": [("3.2.0", at(10, 12)), ("3.1.0", at(1))]}),
        store,
        ["flask"],
        now=NOW + timedelta(hours=1),
    )

    assert rows_of(tmp_path)[-1] == (
        "flask",
        "3.2.0",
        "available",
        "observed",
        "20261210T190000Z-releases",
    )


def test_a_version_that_gets_yanked_is_a_new_row_with_the_stored_upload_time(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"spacy": [("3.8.20", at(8))]}), store, ["spacy"])
    moved = FakePyPI({"spacy": [("3.8.20", at(9, 23))]}, {("spacy", "3.8.20"): "yanked"})

    report = ingest(moved, store, ["spacy"], now=NOW + timedelta(days=1))

    assert store.package_releases()[("spacy", "3.8.20")] == PackageRelease(
        "spacy", "3.8.20", at(8), "yanked"
    )
    assert report.yanked == 1


def test_a_stored_version_missing_from_the_feed_and_gone_is_removed_and_hidden(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"x": [("2.0.0", at(8)), ("1.9.0", at(1))]}), store, ["x"])
    gone = FakePyPI({"x": [("1.9.0", at(1))]}, {("x", "2.0.0"): "removed"})

    report = ingest(gone, store, ["x"], now=NOW + timedelta(days=1))

    rows = list(store.package_releases().values())
    assert store.package_releases()[("x", "2.0.0")].status == "removed"
    assert report.removed == 1
    assert [r.version for r in recent(rows, end=NOW.date())] == []
    assert latest(rows)[0].version == "1.9.0"


def test_a_known_version_outside_the_window_is_not_checked_nor_resent(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"x": [("1.0", at(1) - timedelta(days=60))]}), store, ["x"])
    source = FakePyPI({"x": [("1.0", at(1) - timedelta(days=60))]}, {("x", "1.0"): "yanked"})

    ingest(source, store, ["x"], now=NOW + timedelta(days=1))

    assert source.asked_status == []
    assert store.package_releases()[("x", "1.0")].status is None


def test_a_stored_version_that_leaves_the_window_stops_being_checked(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"x": [("1.0", at(4))]}), store, ["x"])
    later = FakePyPI({"x": [("1.0", at(4))]})

    ingest(later, store, ["x"], now=NOW + timedelta(days=1))

    assert later.asked_status == []


def test_a_library_new_to_the_catalog_is_backfill_even_if_others_are_stored(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"flask": [("3.1.0", at(1))]}), store, ["flask"])

    ingest(
        FakePyPI(
            {"flask": [("3.2.0", at(10, 12)), ("3.1.0", at(1))], "attrs": [("25.4.0", at(2))]}
        ),
        store,
        ["flask", "attrs"],
        now=NOW + timedelta(hours=1),
    )

    by_version = {(r[0], r[1]): r[3] for r in rows_of(tmp_path)}
    assert by_version[("attrs", "25.4.0")] == "backfill"
    assert by_version[("flask", "3.2.0")] == "observed"


def test_a_library_that_failed_the_first_day_is_backfill_the_next(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"x": SourceError("HTTP 500"), "y": [("1.0", at(1))]}), store, ["x", "y"])

    ingest(
        FakePyPI({"x": [("2.0", at(1))], "y": [("1.0", at(1))]}),
        store,
        ["x", "y"],
        now=NOW + timedelta(days=1),
    )

    assert {(r[0], r[3]) for r in rows_of(tmp_path)} == {("x", "backfill"), ("y", "backfill")}


def failing(count: int, total: int = 500) -> tuple[FakePyPI, list[str]]:
    projects = [f"p{i:03d}" for i in range(total)]
    feeds = {p: [("1.0", at(1))] for p in projects}
    for p in projects[:count]:
        feeds[p] = SourceError("HTTP 503")
    return FakePyPI(feeds), projects


def test_up_to_five_percent_of_failed_libraries_is_still_ok(tmp_path):
    source, projects = failing(25)

    report = ingest(source, Store(tmp_path), projects)

    assert report.status == "ok"
    assert len(report.failed) == 25


def test_more_than_five_percent_of_failed_libraries_is_partial(tmp_path):
    source, projects = failing(26)

    report = ingest(source, Store(tmp_path), projects)

    assert report.status == "partial"
    assert len(rows_of(tmp_path)) == 474


def test_all_libraries_failing_is_failed(tmp_path):
    source, projects = failing(20, 20)

    assert ingest(source, Store(tmp_path), projects).status == "failed"


def test_failures_are_recorded_by_name_and_code_without_response_text(tmp_path):
    source = FakePyPI(
        {
            "gone": ProjectNotFound("pypi rss gone: HTTP 404"),
            "bad": MalformedResponse("pypi rss bad: XML inválido <secret>"),
            "down": SourceError("pypi rss down: HTTP 503"),
        }
    )

    report = ingest(source, Store(tmp_path), ["gone", "bad", "down"])

    assert sorted(report.failed) == [
        ("bad", "malformed"),
        ("down", "source_error"),
        ("gone", "not_found"),
    ]
    assert "secret" not in (tmp_path / "runs" / "releases" / f"{report.id}.json").read_text()


def statuses_failing(count: int, total: int = 100):
    projects = [f"p{i:03d}" for i in range(total)]
    feeds = {p: [("1.0", at(8))] for p in projects}
    statuses = {(p, "1.0"): SourceError("HTTP 503") for p in projects[:count]}
    return FakePyPI(feeds, statuses), projects


def test_failed_status_checks_over_five_percent_are_partial(tmp_path):
    source, projects = statuses_failing(6)

    report = ingest(source, Store(tmp_path), projects)

    assert (report.status, report.status_checked, report.status_failed) == ("partial", 100, 6)


def test_failed_status_checks_up_to_five_percent_are_ok_and_the_new_row_has_no_status(tmp_path):
    source, projects = statuses_failing(5)
    store = Store(tmp_path)

    assert ingest(source, store, projects).status == "ok"
    assert store.package_releases()[("p000", "1.0")].status is None


def test_a_failed_status_check_leaves_a_known_version_untouched(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"x": [("1.0", at(8))]}), store, ["x"])
    flaky = FakePyPI({"x": [("1.0", at(8))]}, {("x", "1.0"): SourceError("HTTP 503")})

    report = ingest(flaky, store, ["x"], now=NOW + timedelta(days=1))

    assert store.package_releases()[("x", "1.0")].status == "available"
    assert report.status_failed == 1


class Clock:
    def __init__(self, step: float) -> None:
        self.now, self.step = 0.0, step

    def __call__(self) -> float:
        self.now += self.step
        return self.now


def test_the_deadline_stops_the_run_as_partial_and_records_the_skipped(tmp_path):
    projects = [f"p{i}" for i in range(10)]
    source = FakePyPI({p: [("1.0", at(1))] for p in projects})

    report = ingest(
        source, Store(tmp_path), projects, deadline=timedelta(seconds=3.5), clock=Clock(1.0)
    )

    assert report.status == "partial"
    assert len(source.asked_feeds) + len(report.skipped) == 10
    assert set(source.asked_feeds).isdisjoint(report.skipped)
    assert report.projects == len(source.asked_feeds) < 10


def test_the_starting_library_rotates_from_one_day_to_the_next(tmp_path):
    projects = [f"p{i}" for i in range(7)]
    today, tomorrow = FakePyPI(), FakePyPI()

    ingest(today, Store(tmp_path / "a"), projects)
    ingest(tomorrow, Store(tmp_path / "b"), projects, now=NOW + timedelta(days=1))

    assert sorted(today.asked_feeds) == sorted(projects)
    assert today.asked_feeds[0] != tomorrow.asked_feeds[0]


def test_an_unexpected_error_is_recorded_and_raised(tmp_path):
    store = Store(tmp_path)

    with pytest.raises(ZeroDivisionError):
        ingest(FakePyPI({"x": ZeroDivisionError()}), store, ["x"])

    [report] = store.package_releases_runs()
    assert report.status == "failed"
    assert report.problems[0].code == "internal_error"


def test_a_write_failure_is_failed(tmp_path):
    store = Store(tmp_path)
    store.append(
        PackageReleaseBatch("pypi", (PackageRelease("y", "0.1", at(1), None),)),
        Run("20261210T180000Z-releases-backfill", NOW, "backfill"),
    )

    report = ingest(FakePyPI({"x": [("1.0", at(1))]}), store, ["x"])

    assert report.status == "failed"
    assert report.problems[0].code == "write_error"


def test_requests_and_invalid_versions_come_from_the_source(tmp_path):
    source = FakePyPI({"x": [("1.0", at(8))]})
    source.invalid_versions = 2

    report = ingest(source, Store(tmp_path), ["x"])

    assert (report.requests, report.invalid_versions) == (2, 2)


# --- frescura ---


def recorded(tmp_path, *runs: tuple[datetime, str]):
    store = Store(tmp_path)
    for moment, status in runs:
        feeds = {"x": [("1.0", at(1))]} if status != "failed" else {"x": SourceError("HTTP 500")}
        ingest(FakePyPI(feeds), store, ["x"], now=moment)
    return store.package_releases_runs()


def test_three_days_without_a_good_run_is_fine_and_one_second_more_is_stale(tmp_path):
    runs = recorded(tmp_path, (NOW, "ok"))

    assert timedelta(days=3) == RELEASES_STALE_AFTER
    assert not stale_releases(runs, now=NOW + timedelta(days=3))
    assert stale_releases(runs, now=NOW + timedelta(days=3, seconds=1))


def test_a_partial_run_counts_as_good(tmp_path):
    store = Store(tmp_path)
    ingest(FakePyPI({"x": [("1.0", at(1))]}), store, ["x"], deadline=timedelta(0), clock=Clock(1))
    [run] = store.package_releases_runs()

    assert run.status == "partial"
    assert last_good_releases([run]) == NOW


def test_failed_runs_do_not_refresh_and_without_a_good_one_count_from_the_first_try(tmp_path):
    runs = recorded(tmp_path, (NOW, "failed"), (NOW + timedelta(days=2), "failed"))

    assert last_good_releases(runs) is None
    assert not stale_releases(runs, now=NOW + timedelta(days=3))
    assert stale_releases(runs, now=NOW + timedelta(days=3, seconds=1))


def test_no_runs_is_not_stale():
    assert not stale_releases((), now=NOW)
