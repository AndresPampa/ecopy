"""`discover_view`: lo que muestran /discover/ y la portada, calculado en cada build."""

from datetime import UTC, date, datetime, timedelta

from ecopy.metrics import discover_view
from ecopy.models import DiscoveredRepo, DiscoverSnapshot

CAPTURED = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)


def repo(repo_id: int, **changes) -> DiscoveredRepo:
    values = {
        "repo_id": repo_id,
        "full_name": f"owner{repo_id}/repo{repo_id}",
        "description": "A tool.",
        "created_at": datetime(2026, 11, 3, 23, 0, tzinfo=UTC),
        "license": "MIT",
        "topics": ("cli",),
        "stars": 1000 - repo_id,
    }
    return DiscoveredRepo(**{**values, **changes})


def snapshot(*repos: DiscoveredRepo) -> DiscoverSnapshot:
    return DiscoverSnapshot(
        CAPTURED, "r", "github", "q", repos or tuple(repo(i) for i in range(1, 8))
    )


def view(snap=None, *, excluded=frozenset(), repos=(), today=date(2026, 12, 3)):
    return discover_view(snap or snapshot(), excluded=excluded, catalog_repos=repos, today=today)


def test_each_row_has_its_rank_link_and_age_in_days():
    first = view().rows[0]

    assert (first.rank, first.full_name, first.stars) == (1, "owner1/repo1", 999)
    assert first.url == "https://github.com/owner1/repo1"
    assert first.age_days == 30  # 3 de noviembre a 3 de diciembre, en días UTC
    assert (first.description, first.license, first.topics) == ("A tool.", "MIT", ("cli",))


def test_the_home_page_gets_the_first_five():
    assert [r.rank for r in view().top] == [1, 2, 3, 4, 5]


def test_an_excluded_repo_disappears_and_the_ranks_close_up():
    rows = view(excluded=frozenset({2})).rows

    assert [(r.rank, r.full_name) for r in rows[:2]] == [(1, "owner1/repo1"), (2, "owner3/repo3")]
    assert len(rows) == 6


def test_the_catalog_mark_follows_repos_yaml_whatever_the_case():
    snap = snapshot(repo(1), repo(2, full_name="Owner2/Repo2"), repo(3))
    rows = view(snap, repos=("owner2/REPO2", "OWNER3/Repo3", "other/x")).rows

    assert [r.in_catalog for r in rows] == [False, True, True]


def test_at_most_fifty_rows_are_shown():
    big = snapshot(*(repo(i) for i in range(1, 61)))

    assert len(view(big).rows) == 50


def test_a_list_nine_days_old_is_fresh_and_ten_is_stale():
    nine = view(today=date(2026, 12, 12))
    ten = view(today=CAPTURED.date() + timedelta(days=10))

    assert (nine.captured_on, nine.age_days, nine.stale) == (date(2026, 12, 3), 9, False)
    assert (ten.age_days, ten.stale) == (10, True)
