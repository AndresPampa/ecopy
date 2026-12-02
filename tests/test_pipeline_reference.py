"""Ingesta de referencia (PEPs, endoflife.date): cada fuente por su lado y sin tocar el estado
del sitio."""

from datetime import UTC, date, datetime

import pytest

from ecopy.models import (
    Pep,
    PepBatch,
    Problem,
    PythonCycle,
    PythonCycleBatch,
    ReferenceReport,
    SourceOutcome,
)
from ecopy.pipeline import ingest_reference, last_good, stale_sources
from ecopy.sources.clickpy import SourceError
from ecopy.store import Store
from ecopy.validate import MIN_CYCLES, MIN_PEPS

NOW = datetime(2026, 11, 30, 6, 0, tzinfo=UTC)
EXPECTED = {"1.0": date(2000, 1, 1)}


class FakePeps:
    def __init__(self, count=MIN_PEPS, error: Exception | None = None) -> None:
        self.count, self.error = count, error

    def fetch(self) -> PepBatch:
        if self.error:
            raise self.error
        rows = (Pep(n, f"PEP {n}", "Final", "Standards Track", "3.10") for n in range(self.count))
        return PepBatch("peps", tuple(rows))


class FakeCycles:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    def python(self) -> PythonCycleBatch:
        if self.error:
            raise self.error
        rows = (
            PythonCycle(f"1.{n}", date(2000, 1, 1), None, None, None, None, None)
            for n in range(MIN_CYCLES)
        )
        return PythonCycleBatch("endoflife", tuple(rows))


def run(store, peps=None, cycles=None):
    return ingest_reference(
        peps or FakePeps(), cycles or FakeCycles(), store, expected=EXPECTED, now=NOW
    )


def test_both_sources_are_saved_and_the_run_is_recorded(tmp_path):
    store = Store(tmp_path)

    report = run(store)

    assert len(store.peps()) == MIN_PEPS
    assert len(store.python_cycles()) == MIN_CYCLES
    assert {name: o.status for name, o in report.sources.items()} == {
        "peps": "ok",
        "endoflife": "ok",
    }
    assert report.sources["peps"].new_rows == MIN_PEPS
    assert store.reference_runs() == (report,)


def test_a_failing_source_does_not_stop_the_other(tmp_path):
    store = Store(tmp_path)

    report = run(store, peps=FakePeps(error=SourceError("peps: HTTP 503")))

    assert store.peps() == {}
    assert len(store.python_cycles()) == MIN_CYCLES
    assert report.sources["peps"].status == "failed"
    assert report.sources["peps"].problems[0].code == "source_error"
    assert report.sources["endoflife"].status == "ok"


def test_a_rejected_capture_writes_nothing(tmp_path):
    store = Store(tmp_path)

    report = run(store, peps=FakePeps(count=3))

    assert store.peps() == {}
    assert [p.code for p in report.sources["peps"].problems] == ["reference_too_small"]


def test_reference_runs_never_touch_the_site_status(tmp_path):
    store = Store(tmp_path)

    run(store, peps=FakePeps(error=SourceError("caído")))

    assert store.runs() == ()


def test_an_unexpected_error_is_recorded_the_other_source_finishes_and_it_is_raised(tmp_path):
    store = Store(tmp_path)

    with pytest.raises(ZeroDivisionError):
        run(store, peps=FakePeps(error=ZeroDivisionError()))

    [report] = store.reference_runs()
    assert report.sources["peps"].problems[0].code == "internal_error"
    assert report.sources["endoflife"].status == "ok"
    assert len(store.python_cycles()) == MIN_CYCLES


def recorded(day: int, peps="ok", endoflife="ok") -> ReferenceReport:
    def outcome(status):
        return SourceOutcome(
            status, () if status == "ok" else (Problem("source_error", "", ""),), 0, 0
        )

    captured = datetime(2026, 11, day, 6, tzinfo=UTC)
    return ReferenceReport(
        f"{captured:%Y%m%dT%H%M%SZ}",
        captured,
        {"peps": outcome(peps), "endoflife": outcome(endoflife)},
    )


def test_last_good_capture_is_the_newest_ok_run_of_each_source():
    runs = (recorded(20), recorded(21, peps="failed"), recorded(22, endoflife="failed"))

    assert last_good(runs) == {
        "peps": datetime(2026, 11, 22, 6, tzinfo=UTC),
        "endoflife": datetime(2026, 11, 21, 6, tzinfo=UTC),
    }


def test_a_source_is_stale_after_seven_days_without_a_good_capture():
    runs = (recorded(22), recorded(29, peps="failed"), recorded(30, peps="failed"))

    assert stale_sources(runs, now=datetime(2026, 11, 29, 6, tzinfo=UTC)) == []
    assert stale_sources(runs, now=datetime(2026, 11, 29, 6, 1, tzinfo=UTC)) == ["peps"]


def test_a_source_that_never_worked_is_stale_once_its_first_try_is_old():
    runs = (recorded(20, peps="failed"), recorded(27, peps="failed"))

    assert stale_sources(runs, now=datetime(2026, 11, 27, 6, tzinfo=UTC)) == []
    assert stale_sources(runs, now=datetime(2026, 11, 28, 6, tzinfo=UTC)) == ["peps"]
