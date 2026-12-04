"""Store de Descubrir (8b): números append-only en `discover_stars`, texto en una instantánea
que se reemplaza fuera de `raw/`, y registros de corrida aparte."""

import json
from datetime import UTC, date, datetime

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ecopy.models import (
    DiscoveredRepo,
    DiscoverReport,
    DiscoverSnapshot,
    DiscoverStar,
    DiscoverStarsBatch,
    Problem,
    Run,
)
from ecopy.store import InvalidSnapshot, Store

NOW = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)
FORBIDDEN = {"owner", "login", "avatar", "html_url"}


def run(run_id: str = "20261203T060000Z-discover", when: datetime = NOW) -> Run:
    return Run(run_id, when, "observed")


def repo(repo_id: int = 1, **changes) -> DiscoveredRepo:
    values = {
        "repo_id": repo_id,
        "full_name": f"owner{repo_id}/repo{repo_id}",
        "description": "A tool.",
        "created_at": datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
        "license": "MIT",
        "topics": ("cli",),
        "stars": 500,
    }
    return DiscoveredRepo(**{**values, **changes})


def snapshot(*repos: DiscoveredRepo, run_id: str = "20261203T060000Z") -> DiscoverSnapshot:
    return DiscoverSnapshot(NOW, run_id, "github", "language:Python", repos or (repo(),))


def report(report_id: str = "20261203T060000Z", **changes) -> DiscoverReport:
    values = {
        "id": report_id,
        "captured_at": NOW,
        "kind": "search",
        "status": "ok",
        "requests": 2,
        "pages": 2,
        "candidates": 200,
        "dropped": {"template": 2},
        "chosen": 50,
        "new_rows": 50,
        "problems": (),
    }
    return DiscoverReport(**{**values, **changes})


def stars(*rows: tuple[int, date, int]) -> DiscoverStarsBatch:
    return DiscoverStarsBatch("github", tuple(DiscoverStar(*row) for row in rows))


# --- discover_stars ---


def test_discover_stars_are_written_by_year_with_their_provenance(tmp_path):
    [path] = Store(tmp_path).append(stars((7, date(2026, 12, 3), 500)), run()).paths

    assert (
        path == tmp_path / "raw/github/discover_stars/year=2026/20261203T060000Z-discover.parquet"
    )
    row = pq.read_table(path).to_pylist()[0]
    assert (row["repo_id"], row["date"], row["stars"]) == (7, date(2026, 12, 3), 500)
    assert (row["source"], row["ingestion_run_id"]) == ("github", "20261203T060000Z-discover")


def test_the_same_stars_on_the_same_day_write_nothing(tmp_path):
    store = Store(tmp_path)
    store.append(stars((7, date(2026, 12, 3), 500)), run())

    again = store.append(stars((7, date(2026, 12, 3), 500)), run("20261203T090000Z-discover"))

    assert again.paths == [] and again.new_rows == 0


def test_discover_stars_keep_the_schema_of_star_totals_with_an_integer_id(tmp_path):
    [path] = Store(tmp_path).append(stars((7, date(2026, 12, 3), 500)), run()).paths

    schema = pq.read_schema(path).remove_metadata()
    assert schema.names == [
        "repo_id",
        "date",
        "stars",
        "source",
        "acquisition",
        "captured_at",
        "ingestion_run_id",
    ]
    assert schema.field("repo_id").type == pa.int64()
    assert schema.field("date").type == pa.date32()


# --- instantánea ---


def test_the_snapshot_is_read_back_identically(tmp_path):
    store = Store(tmp_path)
    store.write_discover_snapshot(snapshot(repo(1), repo(2, description=None, license=None)))

    assert store.discover_snapshot() == snapshot(repo(1), repo(2, description=None, license=None))


def test_a_missing_snapshot_is_none(tmp_path):
    assert Store(tmp_path).discover_snapshot() is None


def test_the_snapshot_is_replaced_whole_and_never_written_under_raw(tmp_path):
    store = Store(tmp_path)
    store.write_discover_snapshot(snapshot(repo(1), repo(2)))
    store.write_discover_snapshot(snapshot(repo(3), run_id="20261210T060000Z"))

    assert store.discover_snapshot() == snapshot(repo(3), run_id="20261210T060000Z")
    assert [p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file()] == [
        tmp_path.joinpath("discover/latest.json").relative_to(tmp_path)
    ]


def test_the_snapshot_and_stars_never_carry_owner_keys(tmp_path):
    store = Store(tmp_path)
    store.write_discover_snapshot(snapshot())
    [path] = store.append(stars((1, date(2026, 12, 3), 500)), run()).paths

    def keys(value) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        if isinstance(value, list):
            return {k for v in value for k in keys(v)}
        return set()

    written = json.loads((tmp_path / "discover/latest.json").read_text())
    assert not FORBIDDEN & keys(written)
    assert not FORBIDDEN & set(pq.read_schema(path).names)


def write_raw(tmp_path, data) -> None:
    (tmp_path / "discover").mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data)
    (tmp_path / "discover/latest.json").write_text(text)


def valid_json(tmp_path) -> dict:
    Store(tmp_path).write_discover_snapshot(snapshot())
    return json.loads((tmp_path / "discover/latest.json").read_text())


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda d: "{no es json",
        lambda d: {**d, "extra": 1},
        lambda d: {k: v for k, v in d.items() if k != "query"},
        lambda d: {**d, "source": "pypi"},
        lambda d: {**d, "captured_at": "2026-12-03T06:00:00"},
        lambda d: {**d, "repos": [{**d["repos"][0], "stars": "500"}]},
        lambda d: {**d, "repos": [{**d["repos"][0], "owner": {"login": "x"}}]},
        lambda d: {**d, "repos": [{**d["repos"][0], "full_name": "a/.."}]},
        lambda d: {**d, "repos": [{**d["repos"][0], "repo_id": True}]},
        lambda d: [],
    ],
)
def test_a_hand_edited_invalid_snapshot_is_rejected(tmp_path, corrupt):
    write_raw(tmp_path, corrupt(valid_json(tmp_path)))

    with pytest.raises(InvalidSnapshot):
        Store(tmp_path).discover_snapshot()


def test_reading_repeats_the_cleaning_rules(tmp_path):
    data = valid_json(tmp_path)
    data["repos"][0].update(description="ok‮", topics=["cli", "Bad Topic"], license="<b>")
    write_raw(tmp_path, data)

    (read,) = Store(tmp_path).discover_snapshot().repos

    assert (read.description, read.topics, read.license) == ("ok", ("cli",), None)


# --- registros ---


def test_discover_runs_are_recorded_apart_and_read_back(tmp_path):
    store = Store(tmp_path)
    failed = report(
        "20261204T060000Z",
        status="failed",
        problems=(Problem("rate_limited", "discover", "x"),),
    )

    store.record_discover_run(failed)
    store.record_discover_run(report())

    assert (tmp_path / "runs/discover/20261203T060000Z.json").exists()
    assert store.runs() == ()
    assert store.discover_runs() == (report(), failed)
