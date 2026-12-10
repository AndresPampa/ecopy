"""Reglas puras de la Etapa 8c: versión segura, tipo de cambio, ventana y última versión."""

from datetime import UTC, date, datetime, timedelta, timezone

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ecopy.models import PackageRelease
from ecopy.releases import clean_version, in_window, kind, latest, recent


@pytest.mark.parametrize("text", ["1.0", "2.8.0rc1", "1!2.0", "1.0+local.7", "2024.12.1", "a" * 64])
def test_a_safe_version_is_kept_as_is(text):
    assert clean_version(text) == text


@pytest.mark.parametrize(
    "text", ["<script>", "1.0 beta", "..", ".1", "a" * 65, "1.0‮", "", "1/0", "-1"]
)
def test_an_unsafe_version_is_rejected(text):
    assert clean_version(text) is None


@pytest.mark.parametrize(
    ("version", "earlier", "expected"),
    [
        ("3.0.0", ["2.9.1", "2.9.0"], "major"),
        ("2.10.0", ["2.9.1"], "minor"),
        ("2.9.2", ["2.9.1", "2.8.0"], "patch"),
        ("1.2.3.post1", ["1.2.3"], "patch"),
        ("1.2.9", ["2.0.0", "1.2.8"], "patch"),
        ("2.0", ["1.9", "2.0rc1"], "major"),
        ("2.1.0", ["2.0.0", "2.1.0rc1", "2.1.0.dev3"], "minor"),
        ("1.0", [], "unknown"),
        ("1.0", ["1.0rc1", "0.9b2"], "unknown"),
        ("1.0", ["1.0", "2.0"], "unknown"),
        ("1.0beta5prerelease", ["0.9"], "unknown"),
        ("1.1", ["1.0beta5prerelease", "1.0"], "minor"),
    ],
)
def test_the_kind_compares_with_the_highest_earlier_stable(version, earlier, expected):
    assert kind(version, earlier, calver=False) == expected


def test_a_first_number_from_2000_on_is_a_date_version():
    assert kind("2026.12.1", ["2025.11.3"], calver=False) == "date"
    assert kind("1999.1", ["1998.1"], calver=False) == "major"


def test_the_catalog_can_mark_a_library_as_calver():
    assert kind("26.0", ["25.3"], calver=True) == "date"


def test_an_illegible_version_is_unknown_even_if_calver():
    assert kind("nope", ["1.0"], calver=True) == "unknown"


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def test_the_window_is_the_seven_days_ending_on_end():
    end = date(2026, 12, 10)

    assert not in_window(at("2026-12-03T23:59:59"), end=end)
    assert in_window(at("2026-12-04T00:00:00"), end=end)
    assert in_window(at("2026-12-10T23:59:59"), end=end)
    assert not in_window(at("2026-12-11T00:00:00"), end=end)


def test_the_window_uses_the_utc_day():
    end = date(2026, 12, 10)
    late = datetime(2026, 12, 3, 23, 30, tzinfo=UTC).astimezone(timezone(timedelta(hours=14)))
    early = datetime(2026, 12, 10, 1, 0, tzinfo=UTC).astimezone(timezone(timedelta(hours=-5)))

    assert late.date() == date(2026, 12, 4)
    assert not in_window(late, end=end)
    assert early.date() == date(2026, 12, 9)
    assert in_window(early, end=end)


def release(version, day="2026-12-08T10:00:00", status="available", project="x"):
    return PackageRelease(project, version, at(day), status)


def test_recent_keeps_visible_stable_versions_in_the_window_newest_first():
    rows = [
        release("1.1", "2026-12-08T10:00:00"),
        release("2.0rc1", "2026-12-09T10:00:00"),
        release("2.0.dev1", "2026-12-09T10:00:00"),
        release("1.0.9", "2026-12-07T10:00:00", status="yanked"),
        release("1.0.8", "2026-12-07T10:00:00", status="removed"),
        release("1.0.7", "2026-12-07T10:00:00", status=None),
        release("0.9", "2026-11-20T10:00:00"),
        release("1.0beta5prerelease", "2026-12-08T10:00:00"),
        release("3.0", "2026-12-09T10:00:00", project="a"),
    ]

    found = recent(rows, end=date(2026, 12, 10))

    assert [(row.project, row.version) for row in found] == [
        ("a", "3.0"),
        ("x", "1.1"),
        ("x", "1.0.7"),
    ]


def test_latest_gives_the_highest_stable_and_a_newer_prerelease():
    rows = [
        release("2.8.0"),
        release("2.9.0", status="yanked"),
        release("2.9.1", status="removed"),
        release("3.0.0rc1"),
        release("2.7.5"),
    ]

    stable, pre = latest(rows)

    assert stable.version == "2.8.0"
    assert pre.version == "3.0.0rc1"


def test_latest_drops_a_prerelease_older_than_the_stable():
    stable, pre = latest([release("2.0"), release("2.0rc1"), release("legacy-name")])

    assert stable.version == "2.0"
    assert pre is None


def test_latest_without_stable_still_shows_the_prerelease():
    assert latest([release("1.0a1")]) == (None, release("1.0a1"))
    assert latest([]) == (None, None)


versions = st.tuples(st.integers(0, 30), st.integers(0, 30), st.integers(0, 30)).map(
    lambda parts: ".".join(map(str, parts))
)


@given(versions, st.lists(versions, max_size=8))
def test_kind_is_never_major_when_the_first_number_did_not_change(version, earlier):
    found = kind(version, earlier, calver=False)
    lower = [
        e for e in earlier if tuple(map(int, e.split("."))) < tuple(map(int, version.split(".")))
    ]
    if found == "major":
        highest = max(lower, key=lambda e: tuple(map(int, e.split("."))))
        assert highest.split(".")[0] != version.split(".")[0]


rows_strategy = st.lists(
    st.builds(
        PackageRelease,
        project=st.sampled_from(["a", "b", "c"]),
        version=st.sampled_from(["1.0", "1.1", "2.0rc1", "2.0.dev1", "3.0", "bad-ver"]),
        uploaded_at=st.datetimes(
            min_value=datetime(2026, 11, 25),
            max_value=datetime(2026, 12, 15),
            timezones=st.just(UTC),
        ),
        status=st.sampled_from(["available", "yanked", "removed", None]),
    ),
    max_size=12,
    unique_by=lambda row: (row.project, row.version),
)


@given(rows_strategy, st.randoms())
def test_recent_never_shows_hidden_rows_and_ignores_input_order(rows, random):
    end = date(2026, 12, 10)
    found = recent(rows, end=end)
    shuffled = list(rows)
    random.shuffle(shuffled)

    assert recent(shuffled, end=end) == found
    for row in found:
        assert row.status not in ("yanked", "removed")
        assert row.version in ("1.0", "1.1", "3.0")
        assert end - timedelta(days=6) <= row.uploaded_at.date() <= end
