"""`ingest_discover`: páginas, reintento, selección, orden de escritura y registro de la corrida."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from ecopy.discover import LIMIT
from ecopy.models import RepoCandidate, SearchPage
from ecopy.pipeline import ingest_discover
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.sources.github import BudgetExhausted, RateLimited
from ecopy.store import Store

NOW = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)


def candidate(repo_id: int, **changes) -> RepoCandidate:
    base = RepoCandidate(
        repo_id=repo_id,
        full_name=f"owner{repo_id}/repo{repo_id}",
        description="A tool.",
        created_at=NOW - timedelta(days=30),
        stars=100_000 - repo_id,
        fork=False,
        archived=False,
        disabled=False,
        is_template=False,
        visibility="public",
        language="Python",
        topics=(),
        license="MIT",
        mirror_url=None,
    )
    return replace(base, **changes)


def full_page(number: int, **changes) -> SearchPage:
    first = (number - 1) * 100 + 1
    items = tuple(candidate(i, **changes) for i in range(first, first + 100))
    return SearchPage(10_000, False, items)


class FakeSearch:
    """Responde por número de página: una `SearchPage`, una excepción o una lista de ellas."""

    def __init__(self, pages: dict) -> None:
        self.pages = {k: v if isinstance(v, list) else [v] for k, v in pages.items()}
        self.calls: list[tuple[str, int]] = []
        self.requests = 0

    def search_repositories(self, query: str, page: int) -> SearchPage:
        self.calls.append((query, page))
        self.requests += 1
        answers = self.pages[page]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


def ingest(source, store, **options):
    return ingest_discover(
        source, store, excluded=options.pop("excluded", frozenset()), now=NOW, **options
    )


def test_two_pages_are_asked_for_and_the_top_50_are_saved(tmp_path):
    source = FakeSearch({1: full_page(1), 2: full_page(2)})
    store = Store(tmp_path)

    report = ingest(source, store)

    assert [page for _, page in source.calls] == [1, 2]
    assert source.calls[0][0].startswith("language:Python created:>=2026-09-04")
    assert (report.status, report.kind, report.pages, report.candidates) == ("ok", "search", 2, 200)
    assert (report.chosen, report.new_rows, report.requests) == (LIMIT, LIMIT, 2)
    snapshot = store.discover_snapshot()
    assert [r.repo_id for r in snapshot.repos] == list(range(1, 51))
    assert (snapshot.run_id, snapshot.captured_at) == (report.id, NOW)
    assert store.discover_runs() == (report,)
    stars = store.discover_stars()
    assert len(stars) == LIMIT and stars[1] == {date(2026, 12, 3): 99_999}


def test_a_short_first_page_means_there_is_nothing_more_to_ask(tmp_path):
    page = SearchPage(60, False, full_page(1).items[:60])
    source = FakeSearch({1: page})

    report = ingest(source, Store(tmp_path))

    assert [p for _, p in source.calls] == [1]
    assert (report.status, report.chosen) == ("ok", LIMIT)


def test_more_pages_are_asked_for_when_the_filters_leave_fewer_than_50(tmp_path):
    forks = {1: full_page(1, fork=True), 2: full_page(2, fork=True), 3: full_page(3, fork=True)}
    source = FakeSearch({**forks, 4: full_page(4)})

    report = ingest(source, Store(tmp_path))

    assert [p for _, p in source.calls] == [1, 2, 3, 4]
    assert (report.status, report.dropped["fork"]) == ("ok", 300)


def test_fewer_than_50_after_five_pages_fails_and_writes_nothing(tmp_path):
    source = FakeSearch({n: full_page(n, fork=True) for n in range(1, 6)})
    store = Store(tmp_path)

    report = ingest(source, store)

    assert len(source.calls) == 5
    assert report.status == "failed"
    assert [p.code for p in report.problems] == ["too_few"]
    assert store.discover_snapshot() is None
    assert not (tmp_path / "raw").exists()


def test_incomplete_results_are_retried_once(tmp_path):
    incomplete = replace(full_page(1), incomplete_results=True)
    source = FakeSearch({1: [incomplete, full_page(1)], 2: full_page(2)})

    report = ingest(source, Store(tmp_path))

    assert [p for _, p in source.calls] == [1, 1, 2]
    assert report.status == "ok"


def test_results_still_incomplete_after_the_retry_fail(tmp_path):
    incomplete = replace(full_page(1), incomplete_results=True)
    store = Store(tmp_path)

    report = ingest(FakeSearch({1: incomplete}), store)

    assert [p.code for p in report.problems] == ["incomplete_results"]
    assert store.discover_snapshot() is None


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (RateLimited(None), "rate_limited"),
        (BudgetExhausted("poca cuota"), "budget_exhausted"),
        (MalformedResponse("forma"), "source_error"),
        (SourceError("422"), "source_error"),
    ],
)
def test_an_error_on_page_two_writes_nothing_and_is_recorded(tmp_path, error, code):
    store = Store(tmp_path)

    report = ingest(FakeSearch({1: full_page(1), 2: error}), store)

    assert report.status == "failed"
    assert [p.code for p in report.problems] == [code]
    assert store.discover_snapshot() is None
    assert not (tmp_path / "raw").exists()
    assert store.discover_runs() == (report,)


def test_a_failed_snapshot_replace_after_the_append_is_recorded_as_failed(tmp_path, monkeypatch):
    store = Store(tmp_path)

    def broken(snapshot):
        raise OSError("disco lleno")

    monkeypatch.setattr(store, "write_discover_snapshot", broken)

    report = ingest(FakeSearch({1: full_page(1), 2: full_page(2)}), store)

    assert report.status == "failed"
    assert [p.code for p in report.problems] == ["snapshot_write"]
    assert report.new_rows == LIMIT
    assert (tmp_path / "raw/github/discover_stars").exists()


def test_an_unexpected_error_is_recorded_and_raised(tmp_path):
    store = Store(tmp_path)

    with pytest.raises(ZeroDivisionError):
        ingest(FakeSearch({1: ZeroDivisionError()}), store)

    (report,) = store.discover_runs()
    assert report.status == "failed"
    assert [p.code for p in report.problems] == ["internal_error"]


def test_an_excluded_repo_gets_no_star_row(tmp_path):
    store = Store(tmp_path)

    ingest(FakeSearch({1: full_page(1), 2: full_page(2)}), store, excluded=frozenset({1}))

    assert 1 not in store.discover_stars()
    assert 1 not in {r.repo_id for r in store.discover_snapshot().repos}


def test_the_run_record_has_counts_and_never_a_repo_name(tmp_path):
    store = Store(tmp_path)

    ingest(FakeSearch({1: full_page(1), 2: full_page(2)}), store)

    (path,) = (tmp_path / "runs/discover").glob("*.json")
    assert "owner" not in path.read_text()
