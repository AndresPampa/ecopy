"""`ecopy discover`: autocontrol de 7 días, aviso a los 10, token, `--force`, `--prune` y plazo."""

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from ecopy.cli import main
from ecopy.models import DiscoveredRepo, DiscoverReport, DiscoverSnapshot
from ecopy.store import Store
from tests.test_cli import write_catalog

NOW = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)
FIXTURE = Path(__file__).parent / "fixtures/github/search_repositories.json"
ITEM = json.loads(FIXTURE.read_text())["items"][0]


def item(n: int) -> dict:
    created = (NOW - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        **ITEM,
        "id": n,
        "full_name": f"owner{n}/repo{n}",
        "stargazers_count": 100_000 - n,
        "created_at": created,
    }


def github(calls: list | None = None) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request)
        page = int(request.url.params["page"])
        items = [item(n) for n in range((page - 1) * 100 + 1, page * 100 + 1)]
        body = {"total_count": 1000, "incomplete_results": False, "items": items}
        headers = {"x-ratelimit-resource": "search", "x-ratelimit-remaining": "29"}
        return httpx.Response(200, json=body, headers=headers)

    return httpx.Client(transport=httpx.MockTransport(handler))


def down() -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))


def run(tmp_path, http, *extra: str, now: datetime = NOW, sleep=lambda _: None) -> int:
    catalog = write_catalog(tmp_path / "catalog", "fastapi", repos={"fastapi": "owner3/repo3"})
    return main(
        ["discover", "--catalog", str(catalog), "--data", str(tmp_path / "data"), *extra],
        http=http,
        now=lambda: now,
        sleep=sleep,
    )


def recorded(tmp_path, *, days_ago: int, status: str = "ok", kind: str = "search") -> None:
    when = NOW - timedelta(days=days_ago)
    Store(tmp_path / "data").record_discover_run(
        DiscoverReport(f"{when:%Y%m%dT%H%M%SZ}", when, kind, status, 2, 2, 200, {}, 50, 50, ())
    )


@pytest.fixture(autouse=True)
def token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)


def test_a_search_saves_the_list_and_its_record(tmp_path, capsys):
    calls: list = []

    assert run(tmp_path, github(calls)) == 0

    store = Store(tmp_path / "data")
    assert len(store.discover_snapshot().repos) == 50
    assert [r.status for r in store.discover_runs()] == ["ok"]
    assert calls[0].headers["authorization"] == "Bearer t"
    assert "50 repos" in capsys.readouterr().out


def test_without_a_token_it_stops_with_a_clear_error(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    calls: list = []

    assert run(tmp_path, github(calls)) == 1

    assert calls == []
    assert "GITHUB_TOKEN" in capsys.readouterr().err


def test_a_search_six_days_old_is_fresh_enough_and_nothing_is_asked(tmp_path, capsys):
    recorded(tmp_path, days_ago=6)
    calls: list = []

    assert run(tmp_path, github(calls)) == 0

    assert calls == []
    assert len(Store(tmp_path / "data").discover_runs()) == 1


def test_a_search_seven_days_old_is_repeated(tmp_path):
    recorded(tmp_path, days_ago=7)
    calls: list = []

    assert run(tmp_path, github(calls)) == 0

    assert calls


def test_force_searches_even_with_a_fresh_list(tmp_path):
    recorded(tmp_path, days_ago=1)
    calls: list = []

    assert run(tmp_path, github(calls), "--force") == 0

    assert calls


def test_a_recent_failure_or_prune_does_not_count_as_a_search(tmp_path):
    recorded(tmp_path, days_ago=1, status="failed")
    recorded(tmp_path, days_ago=2, kind="prune")
    calls: list = []

    run(tmp_path, github(calls))

    assert calls


@pytest.mark.parametrize(("days_ago", "code"), [(9, 0), (10, 1)])
def test_a_failure_turns_red_once_the_list_is_ten_days_old(tmp_path, capsys, days_ago, code):
    recorded(tmp_path, days_ago=days_ago)

    assert run(tmp_path, down()) == code

    assert "discover" in capsys.readouterr().err


def test_without_any_good_search_the_age_counts_from_the_first_attempt(tmp_path):
    recorded(tmp_path, days_ago=10, status="failed")

    assert run(tmp_path, down()) == 1


def test_a_first_failure_is_only_a_warning(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    assert run(tmp_path, down()) == 0

    assert "::warning title=Descubrir::" in capsys.readouterr().out


def test_prune_removes_an_excluded_repo_without_the_network(tmp_path):
    store = Store(tmp_path / "data")
    repos = tuple(
        DiscoveredRepo(n, f"o{n}/r{n}", None, NOW - timedelta(days=30), None, (), 100 - n)
        for n in (1, 2, 3)
    )
    store.write_discover_snapshot(DiscoverSnapshot(NOW, "x", "github", "q", repos))
    catalog = write_catalog(tmp_path / "catalog", "fastapi")
    (catalog / "repos_excluded.yaml").write_text("excluded:\n  - repo_id: 2\n    reason: retiro\n")
    calls: list = []

    code = main(
        ["discover", "--prune", "--catalog", str(catalog), "--data", str(tmp_path / "data")],
        http=github(calls),
        now=lambda: NOW,
    )

    assert code == 0 and calls == []
    assert [r.repo_id for r in store.discover_snapshot().repos] == [1, 3]
    (record,) = store.discover_runs()
    assert (record.kind, record.status, record.chosen, record.requests) == ("prune", "ok", 2, 0)


def test_prune_without_a_list_does_nothing(tmp_path):
    assert run(tmp_path, github(), "--prune") == 0
    assert Store(tmp_path / "data").discover_snapshot() is None


def test_max_minutes_is_the_deadline_of_the_requests(tmp_path):
    """Sin plazo, un `retry-after` de 100 s se esperaría; con 1 minuto, la corrida corta antes."""
    waits: list[float] = []

    def limited(request):
        return httpx.Response(429, headers={"retry-after": "100"})

    client = httpx.Client(transport=httpx.MockTransport(limited))
    code = run(tmp_path, client, "--max-minutes", "1", sleep=waits.append)

    (report,) = Store(tmp_path / "data").discover_runs()
    assert code == 0 and [p.code for p in report.problems] == ["rate_limited"]
    assert 100 not in waits


# --- build ---


def built(tmp_path, *, excluded: str = "", today: datetime = NOW, monkeypatch=None):
    from tests.test_cli import seed, yearly_catalog

    data, out = tmp_path / "data", tmp_path / "s"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    (catalog / "repos.yaml").write_text("repos:\n  fastapi: O2/R2\n")
    if excluded:
        (catalog / "repos_excluded.yaml").write_text(excluded)
    code = main(
        ["build", "--data", str(data), "--catalog", str(catalog), "--out", str(out)],
        now=lambda: today,
    )
    return code, out


def saved_list(tmp_path, n: int = 3) -> None:
    repos = tuple(
        DiscoveredRepo(i, f"o{i}/r{i}", "desc", NOW - timedelta(days=30), "MIT", (), 100 - i)
        for i in range(1, n + 1)
    )
    Store(tmp_path / "data").write_discover_snapshot(
        DiscoverSnapshot(NOW, "x", "github", "q", repos)
    )


def test_build_publishes_the_saved_list_with_the_catalog_mark(tmp_path):
    saved_list(tmp_path)

    code, out = built(tmp_path)

    page = (out / "en/discover/index.html").read_text()
    assert code == 0 and "o1/r1" in page
    assert page.count("in the catalog") == 1  # o2/r2 está en repos.yaml como O2/R2


def test_excluding_a_repo_removes_it_from_the_next_build_without_a_search(tmp_path):
    saved_list(tmp_path)

    _, out = built(tmp_path, excluded="excluded:\n  - repo_id: 1\n    reason: retiro\n")

    assert "o1/r1" not in (out / "en/discover/index.html").read_text()
    assert "o1/r1" not in (out / "en/index.html").read_text()


def test_build_without_a_list_has_no_discover_page(tmp_path):
    code, out = built(tmp_path)

    assert code == 0 and not (out / "en/discover").exists()


def test_an_invalid_list_is_a_warning_and_the_build_goes_on(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    (tmp_path / "data/discover").mkdir(parents=True)
    (tmp_path / "data/discover/latest.json").write_text("{roto")

    code, out = built(tmp_path)

    assert code == 0 and not (out / "en/discover").exists()
    assert "::warning title=Descubrir::" in capsys.readouterr().out


def test_a_ten_day_old_list_leaves_the_home_page(tmp_path):
    saved_list(tmp_path)

    _, out = built(tmp_path, today=NOW + timedelta(days=10))

    assert "o1/r1" not in (out / "en/index.html").read_text()
    assert 'class="stale"' in (out / "en/discover/index.html").read_text()


def test_build_compares_the_list_with_the_previous_weekly_search(tmp_path):
    from ecopy.models import DiscoverStar, DiscoverStarsBatch, Run

    saved_list(tmp_path)  # o1, o2, o3 con 99, 98 y 97 estrellas
    week_ago = NOW - timedelta(days=7)
    rows = (DiscoverStar(2, week_ago.date(), 50), DiscoverStar(1, week_ago.date(), 40))
    Store(tmp_path / "data").append(
        DiscoverStarsBatch("github", rows), Run("w1-discover", week_ago, "observed")
    )

    _, out = built(tmp_path)

    page = (out / "en/discover/index.html").read_text()
    assert re.findall(r'<span class="move (\w+)">', page) == ["up", "down", "new"]
    home = (out / "en/index.html").read_text()
    assert 'class="move up"' in home
