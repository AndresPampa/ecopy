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


# --- Movimiento contra la búsqueda anterior (como un ranking musical) ---

LAST_WEEK = date(2026, 11, 26)


def moves(history, snap=None, *, excluded=frozenset()):
    rows = discover_view(
        snap or snapshot(),
        excluded=excluded,
        catalog_repos=(),
        today=date(2026, 12, 3),
        history=history,
    ).rows
    return [(r.rank, r.movement, r.previous_rank) for r in rows]


def test_each_repo_moves_against_its_rank_in_the_previous_search():
    # Hace una semana: 3 primero, 2 segundo, 1 tercero; 4 no estaba
    history = {3: {LAST_WEEK: 900}, 2: {LAST_WEEK: 800}, 1: {LAST_WEEK: 700}}
    snap = snapshot(repo(1), repo(2), repo(3), repo(4))

    assert moves(history, snap) == [
        (1, "up", 3),
        (2, "same", 2),
        (3, "down", 1),
        (4, "new", None),
    ]


def test_without_an_earlier_search_there_is_no_movement():
    assert {m for _, m, _ in moves({})} == {None}
    assert {m for _, m, _ in moves({1: {CAPTURED.date(): 999}})} == {None}


def test_only_the_latest_earlier_search_counts():
    older = date(2026, 11, 19)
    history = {1: {older: 1, LAST_WEEK: 500}, 2: {older: 999, LAST_WEEK: 600}}
    snap = snapshot(repo(1), repo(2))

    assert moves(history, snap) == [(1, "up", 2), (2, "down", 1)]


def test_a_repo_that_was_only_in_an_older_search_is_new_again():
    history = {1: {date(2026, 11, 19): 999}, 2: {LAST_WEEK: 600}}
    snap = snapshot(repo(1), repo(2))

    assert moves(history, snap) == [(1, "new", None), (2, "down", 1)]


def test_excluded_repos_leave_the_previous_ranking_too():
    history = {9: {LAST_WEEK: 2000}, 1: {LAST_WEEK: 800}}
    snap = snapshot(repo(1), repo(2))

    assert moves(history, snap, excluded=frozenset({9})) == [(1, "same", 1), (2, "new", None)]


def test_previous_ties_break_by_repo_id_like_the_search():
    history = {2: {LAST_WEEK: 500}, 1: {LAST_WEEK: 500}}
    snap = snapshot(repo(2), repo(1))

    assert moves(history, snap) == [(1, "up", 2), (2, "down", 1)]


def test_the_previous_ranking_keeps_only_the_first_fifty():
    history = {i: {LAST_WEEK: 10_000 - i} for i in range(100, 151)}  # 51 repos
    snap = snapshot(repo(149), repo(150))  # 50.º y 51.º la semana pasada

    assert moves(history, snap) == [(1, "up", 50), (2, "new", None)]


def test_the_view_says_which_search_it_compares_with():
    history = {1: {date(2026, 11, 19): 5, LAST_WEEK: 5}}
    found = discover_view(
        snapshot(), excluded=frozenset(), catalog_repos=(), today=date(2026, 12, 3), history=history
    )

    assert found.previous_on == LAST_WEEK
    assert view().previous_on is None
