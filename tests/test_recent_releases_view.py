"""`recent_releases_view`: lo que muestran /releases/, la portada y la ficha (Etapa 8c)."""

from datetime import UTC, date, datetime

from ecopy.catalog import Catalog
from ecopy.metrics import recent_releases_view
from ecopy.models import PackageRelease
from tests.test_catalog import write

LIBRARIES = [
    {"project": "fastapi", "category": "web"},
    {"project": "pytest", "category": "testing"},
    {"project": "black", "category": "testing", "versioning": "calver"},
    {"project": "odd/name", "category": "web"},
]
END = date(2026, 12, 10)


def load(tmp_path, libraries=LIBRARIES) -> Catalog:
    repos = {"repos": {entry["project"]: None for entry in libraries}}
    return Catalog.load(write(tmp_path / "c", libraries=libraries, top={"years": {}}, repos=repos))


def catalog(tmp_path) -> Catalog:
    return load(tmp_path)


def release(project, version, day, status="available", hour=10):
    return PackageRelease(project, version, datetime(2026, 12, day, hour, tzinfo=UTC), status)


ROWS = [
    release("fastapi", "0.120.0", 1),
    release("fastapi", "0.121.0", 9),
    release("fastapi", "0.122.0rc1", 10),
    release("pytest", "9.0.0", 8),
    release("pytest", "8.9.0", 1),
    release("pytest", "9.0.1", 9, status="yanked"),
    release("pytest", "9.0.2", 9, status="removed"),
    release("black", "26.12.0", 7),
    release("black", "26.11.0", 1),
    release("gone", "1.0", 9),
]


def view(tmp_path, rows=ROWS, downloads=None, today=END, window_end=END):
    return recent_releases_view(
        rows,
        catalog=catalog(tmp_path),
        downloads_30d=downloads or {"fastapi": 100, "pytest": 500, "black": 50},
        window_end=window_end,
        today=today,
    )


def test_the_list_groups_visible_stable_versions_by_day_newest_first(tmp_path):
    found = view(tmp_path)

    assert (found.since, found.until) == (date(2026, 12, 4), END)
    assert [(d.day, [(r.project, r.version, r.kind) for r in d.rows]) for d in found.days] == [
        (date(2026, 12, 9), [("fastapi", "0.121.0", "minor")]),
        (date(2026, 12, 8), [("pytest", "9.0.0", "major")]),
        (date(2026, 12, 7), [("black", "26.12.0", "date")]),
    ]


def test_each_row_carries_its_category_and_a_quoted_pypi_url(tmp_path):
    rows = [release("odd/name", "1.1", 9), release("odd/name", "1.0", 1)]
    [day] = view(tmp_path, rows).days

    assert day.rows[0].category == "web"
    assert day.rows[0].url == "https://pypi.org/project/odd%2Fname/1.1/"


def test_a_yanked_or_removed_version_is_never_the_earlier_one(tmp_path):
    rows = [
        release("pytest", "9.1.0", 9),
        release("pytest", "9.0.5", 2, status="removed"),
        release("pytest", "8.9.0", 1),
    ]

    [day] = view(tmp_path, rows).days

    assert day.rows[0].kind == "major"


def test_libraries_outside_the_catalog_are_left_out(tmp_path):
    projects = {r.project for d in view(tmp_path).days for r in d.rows}

    assert "gone" not in projects
    assert "gone" not in view(tmp_path).latest


def test_the_home_block_has_major_and_minor_versions_of_the_most_downloaded(tmp_path):
    rows = [
        *ROWS,
        release("pytest", "9.1.0", 9),
        release("odd/name", "2.0", 9),
        release("odd/name", "1.0", 1),
    ]

    top = view(tmp_path, rows, {"fastapi": 100, "pytest": 500, "odd/name": 100}).top

    assert [(r.project, r.version) for r in top] == [
        ("pytest", "9.1.0"),
        ("fastapi", "0.121.0"),
        ("odd/name", "2.0"),
    ]


def test_the_home_block_has_at_most_five(tmp_path):
    rows = [release(p, "2.0", 9) for p in ("fastapi", "pytest", "odd/name")]
    rows += [release(p, "1.0", 1) for p in ("fastapi", "pytest", "odd/name")]
    extra = [{"project": f"lib{i}", "category": "web"} for i in range(5)]
    more = load(tmp_path, LIBRARIES + extra)
    rows += [release(f"lib{i}", "2.0", 9) for i in range(5)]
    rows += [release(f"lib{i}", "1.0", 1) for i in range(5)]

    found = recent_releases_view(rows, catalog=more, downloads_30d={}, window_end=END, today=END)

    assert len(found.top) == 5


def test_the_library_page_gets_the_latest_stable_and_a_newer_prerelease(tmp_path):
    latest = view(tmp_path).latest

    assert latest["fastapi"].stable.version == "0.121.0"
    assert latest["fastapi"].stable.kind == "minor"
    assert latest["fastapi"].pre.version == "0.122.0rc1"
    assert latest["pytest"].stable.version == "9.0.0"
    assert latest["pytest"].pre is None


def test_the_window_comes_from_the_data_and_the_age_from_the_clock(tmp_path):
    old = view(tmp_path, window_end=date(2026, 12, 6), today=END)
    fresh = view(tmp_path, window_end=date(2026, 12, 7), today=END)
    other_clock = view(tmp_path, window_end=date(2026, 12, 6), today=date(2026, 12, 20))

    assert (old.age_days, old.stale) == (4, True)
    assert (fresh.age_days, fresh.stale) == (3, False)
    assert other_clock.days == old.days and other_clock.top == old.top


def test_without_versions_in_the_window_there_are_no_days(tmp_path):
    found = view(tmp_path, [release("fastapi", "0.120.0", 1)])

    assert found.days == () and found.top == ()
    assert found.latest["fastapi"].stable.version == "0.120.0"
