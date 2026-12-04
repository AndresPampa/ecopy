"""Política de Descubrir (8b): consulta, filtros, tope por dueño, limpieza y corte. Todo puro."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ecopy.discover import clean, query, select
from ecopy.models import DiscoveredRepo, RepoCandidate

NOW = datetime(2026, 12, 3, 15, 0, tzinfo=UTC)


def candidate(repo_id: int = 1, **changes) -> RepoCandidate:
    base = RepoCandidate(
        repo_id=repo_id,
        full_name=f"owner{repo_id}/repo{repo_id}",
        description="A tool.",
        created_at=NOW - timedelta(days=30),
        stars=1000 - repo_id,
        fork=False,
        archived=False,
        disabled=False,
        is_template=False,
        visibility="public",
        language="Python",
        topics=("cli",),
        license="MIT",
        mirror_url=None,
    )
    return replace(base, **changes)


def chosen_ids(selection) -> list[int]:
    return [repo.repo_id for repo in selection.chosen]


# --- query ---


def test_the_query_asks_for_python_repos_of_the_last_90_days():
    assert query(NOW) == (
        "language:Python created:>=2026-09-04 stars:>=50 fork:false archived:false template:false"
    )


def test_the_query_date_is_the_utc_day_at_the_midnight_edge():
    after_midnight = datetime(2026, 12, 4, 0, 30, tzinfo=UTC)
    assert "created:>=2026-09-05" in query(after_midnight)
    in_buenos_aires = datetime(2026, 12, 3, 22, 0, tzinfo=timezone(timedelta(hours=-3)))
    assert "created:>=2026-09-05" in query(in_buenos_aires)
    just_before = datetime(2026, 12, 3, 23, 59, 59, tzinfo=UTC)
    assert "created:>=2026-09-04" in query(just_before)


# --- filtros, uno por uno ---


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"fork": True}, "fork"),
        ({"archived": True}, "archived"),
        ({"disabled": True}, "disabled"),
        ({"is_template": True}, "template"),
        ({"mirror_url": "https://example.org/x.git"}, "mirror"),
        ({"visibility": "internal"}, "not_public"),
        ({"language": "Jupyter Notebook"}, "language"),
        ({"language": None}, "language"),
        ({"created_at": NOW - timedelta(days=91)}, "too_old"),
        ({"created_at": NOW - timedelta(days=13)}, "too_young"),
        ({"full_name": "a/b/c"}, "invalid_name"),
    ],
)
def test_each_filter_drops_its_repo_and_counts_it(change, reason):
    selection = select([candidate(1), candidate(2, **change)], excluded=frozenset(), now=NOW)

    assert chosen_ids(selection) == [1]
    assert selection.dropped == {reason: 1}
    assert selection.candidates == 2


def test_fourteen_days_old_is_old_enough_and_ninety_is_still_inside_the_window():
    young = candidate(1, created_at=datetime(2026, 11, 19, 23, 59, tzinfo=UTC))
    old = candidate(2, created_at=datetime(2026, 9, 4, 0, 0, tzinfo=UTC))

    assert chosen_ids(select([young, old], excluded=frozenset(), now=NOW)) == [1, 2]


def test_an_excluded_repo_is_dropped_by_id():
    selection = select([candidate(1), candidate(2)], excluded=frozenset({2}), now=NOW)

    assert chosen_ids(selection) == [1]
    assert selection.dropped == {"excluded": 1}


def test_a_repo_seen_twice_counts_once_and_keeps_its_first_appearance():
    first = candidate(1, stars=500)
    again = candidate(1, stars=510)

    selection = select([first, again], excluded=frozenset(), now=NOW)

    assert [repo.stars for repo in selection.chosen] == [500]
    assert selection.dropped == {"duplicate": 1}


def test_an_owner_keeps_only_its_two_most_starred_repos_whatever_the_case():
    repos = [
        candidate(1, full_name="Acme/a", stars=10),
        candidate(2, full_name="acme/b", stars=30),
        candidate(3, full_name="ACME/c", stars=20),
        candidate(4, full_name="other/d", stars=5),
    ]

    selection = select(repos, excluded=frozenset(), now=NOW)

    assert chosen_ids(selection) == [2, 3, 4]
    assert selection.dropped == {"per_owner": 1}


def test_ties_in_stars_are_broken_by_repo_id():
    repos = [candidate(9, stars=100), candidate(3, stars=100), candidate(5, stars=200)]

    assert chosen_ids(select(repos, excluded=frozenset(), now=NOW)) == [5, 3, 9]


def test_the_list_is_cut_at_the_limit_and_the_cut_is_not_a_filter():
    repos = [candidate(i) for i in range(1, 61)]

    selection = select(repos, excluded=frozenset(), now=NOW)

    assert chosen_ids(selection) == list(range(1, 51))
    assert selection.dropped == {}


# --- limpieza ---


def test_a_bidi_override_is_removed_from_the_description():
    repo = clean(candidate(description="safe‮txt.exe"))

    assert repo is not None and repo.description == "safetxt.exe"


def test_a_long_description_is_cut_at_200_characters_with_an_ellipsis():
    repo = clean(candidate(description="x" * 295))

    assert repo is not None
    assert len(repo.description) == 200 and repo.description.endswith("…")


@pytest.mark.parametrize("description", ["", "   ", "​", None])
def test_an_empty_description_leaves_the_repo_without_one(description):
    repo = clean(candidate(description=description))

    assert repo is not None and repo.description is None


@pytest.mark.parametrize(
    "full_name",
    ["a/b/c", "a/.", "a/..", "/b", "a/", "a b/c", "a/" + "x" * 101, "x" * 40 + "/b", "a_b/c"],
)
def test_an_invalid_full_name_drops_the_repo(full_name):
    assert clean(candidate(full_name=full_name)) is None


@pytest.mark.parametrize("full_name", ["a-b/c.d_e-f", "A1/.github", "a/..b"])
def test_a_valid_full_name_is_kept(full_name):
    repo = clean(candidate(full_name=full_name))

    assert repo is not None and repo.full_name == full_name


def test_invalid_topics_are_dropped_and_at_most_five_are_kept():
    topics = ("ok", "Not-Lower", "has space", "x" * 51, "a", "b", "c", "d", "e")

    repo = clean(candidate(topics=topics))

    assert repo is not None and repo.topics == ("ok", "a", "b", "c", "d")


@pytest.mark.parametrize(
    ("spdx", "kept"),
    [
        ("MIT", "MIT"),
        ("NOASSERTION", "NOASSERTION"),
        ("GPL-3.0+", "GPL-3.0+"),
        (None, None),
        ("<b>", None),
        ("x" * 65, None),
    ],
)
def test_the_license_keeps_only_a_plain_spdx_id(spdx, kept):
    repo = clean(candidate(license=spdx))

    assert repo is not None and repo.license == kept


def test_a_cleaned_repo_has_only_repo_fields():
    repo = clean(candidate())

    assert repo == DiscoveredRepo(
        repo_id=1,
        full_name="owner1/repo1",
        description="A tool.",
        created_at=NOW - timedelta(days=30),
        license="MIT",
        topics=("cli",),
        stars=999,
    )


# --- propiedades ---

OWNERS = st.sampled_from(["ana", "ANA", "bo", "cy", "Dee"])


@st.composite
def candidates(draw):
    n = draw(st.integers(0, 40))
    result = []
    for _ in range(n):
        repo_id = draw(st.integers(1, 30))
        result.append(
            candidate(
                repo_id,
                full_name=f"{draw(OWNERS)}/r{repo_id}",
                stars=draw(st.integers(50, 300)),
                created_at=NOW - timedelta(days=draw(st.integers(0, 120))),
                fork=draw(st.booleans()),
                is_template=draw(st.booleans()),
            )
        )
    return result


@given(candidates(), st.integers(1, 10), st.randoms(use_true_random=False))
def test_the_selection_respects_every_rule_and_ignores_input_order(repos, limit, rnd):
    selection = select(repos, excluded=frozenset({7}), now=NOW, limit=limit)
    chosen = selection.chosen

    assert len(chosen) <= limit
    owners = [repo.full_name.split("/")[0].lower() for repo in chosen]
    assert all(owners.count(owner) <= 2 for owner in owners)
    assert len({repo.repo_id for repo in chosen}) == len(chosen)
    assert 7 not in {repo.repo_id for repo in chosen}
    for repo in chosen:
        assert 14 <= (NOW.date() - repo.created_at.date()).days <= 90
    assert [(-r.stars, r.repo_id) for r in chosen] == sorted((-r.stars, r.repo_id) for r in chosen)

    unique = list({repo.repo_id: repo for repo in reversed(repos)}.values())
    shuffled = unique[:]
    rnd.shuffle(shuffled)
    assert (
        select(shuffled, excluded=frozenset({7}), now=NOW, limit=limit).chosen
        == select(unique, excluded=frozenset({7}), now=NOW, limit=limit).chosen
    )
