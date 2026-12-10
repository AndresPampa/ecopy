"""CLI de la Etapa 8c: releases corre dentro de `ingest`, aparte de ClickPy y la referencia."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from ecopy import cli
from ecopy.cli import main
from ecopy.models import PackageReleasesReport
from ecopy.store import Store
from tests.test_cli import options, recorded_clickpy, reference_response, yearly_catalog
from tests.test_cli import seed as seed_downloads

NOW = datetime(2024, 2, 1, 1, 0, tzinfo=UTC)
FEED = (
    b'<?xml version="1.0"?><rss version="2.0"><channel><item><title>1.0</title>'
    b"<pubDate>Wed, 31 Jan 2024 10:00:00 GMT</pubDate></item></channel></rss>"
)


def hosts_client(pypi_up=True, clickpy_up=False):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "pypi.org":
            if not pypi_up:
                return httpx.Response(503)
            if request.url.path.startswith("/rss/"):
                return httpx.Response(200, content=FEED)
            return httpx.Response(200, json={"info": {"yanked": False}})
        if request.url.host in {"peps.python.org", "endoflife.date"}:
            return reference_response(request)
        return httpx.Response(400, text="no")

    return httpx.Client(transport=httpx.MockTransport(handler)), hosts


def test_a_full_ingest_also_captures_recent_releases(tmp_path):
    assert main(["ingest", *options(tmp_path)], http=recorded_clickpy(), now=lambda: NOW) == 0

    store = Store(tmp_path / "data")
    [run] = store.package_releases_runs()
    assert run.status == "ok"
    assert store.peps() and len(store.runs()) == 1


def test_only_releases_asks_only_pypi(tmp_path):
    http, hosts = hosts_client()

    assert (
        main(["ingest", "--only", "releases", *options(tmp_path)], http=http, now=lambda: NOW) == 0
    )

    assert set(hosts) == {"pypi.org"}
    store = Store(tmp_path / "data")
    assert ("fastapi", "1.0") in store.package_releases()
    assert store.runs() == () and store.reference_runs() == ()


def test_only_reference_never_asks_pypi(tmp_path):
    http, hosts = hosts_client()

    main(["ingest", "--only", "reference", *options(tmp_path)], http=http, now=lambda: NOW)

    assert "pypi.org" not in hosts
    assert Store(tmp_path / "data").package_releases_runs() == ()


def test_releases_run_even_when_clickpy_fails(tmp_path):
    http, _ = hosts_client()

    assert main(["ingest", *options(tmp_path)], http=http, now=lambda: NOW) == 1

    assert len(Store(tmp_path / "data").package_releases_runs()) == 1


def test_releases_run_even_when_reference_raises_and_the_error_comes_out_after(
    tmp_path, monkeypatch
):
    def broken(*args, **kwargs):
        raise RuntimeError("bug en la referencia")

    monkeypatch.setattr(cli, "ingest_reference", broken)
    http, _ = hosts_client()

    with pytest.raises(RuntimeError):
        main(["ingest", *options(tmp_path)], http=http, now=lambda: NOW)

    assert len(Store(tmp_path / "data").package_releases_runs()) == 1


def test_a_development_ingest_of_some_projects_skips_releases(tmp_path):
    args = ["ingest", "--project", "fastapi", "--data", str(tmp_path / "data")]

    assert main(args, http=recorded_clickpy(), now=lambda: NOW) == 0

    assert Store(tmp_path / "data").package_releases_runs() == ()


def seed(data, when: datetime, status="ok") -> None:
    Store(data).record_package_releases_run(
        PackageReleasesReport(
            f"{when:%Y%m%dT%H%M%SZ}", when, status, 1, (), (), 0, 0, 0, 0, 0, 0, 1, 1.0, ()
        )
    )


def only_releases(tmp_path, now, http=None) -> int:
    http = http or hosts_client(pypi_up=False)[0]
    return main(["ingest", "--only", "releases", *options(tmp_path)], http=http, now=lambda: now)


def test_a_failed_run_within_three_days_is_only_a_warning(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    seed(tmp_path / "data", NOW - timedelta(days=3))

    assert only_releases(tmp_path, NOW) == 0

    out = capsys.readouterr()
    assert "::warning title=Releases::" in out.out
    assert "failed" in out.out


def test_more_than_three_days_without_a_good_run_fails(tmp_path, capsys):
    seed(tmp_path / "data", NOW - timedelta(days=3, seconds=1))

    assert only_releases(tmp_path, NOW) == 1

    assert "releases sin una corrida buena hace más de 3 días" in capsys.readouterr().err


def test_a_partial_run_counts_as_good(tmp_path):
    seed(tmp_path / "data", NOW - timedelta(days=1), status="partial")

    assert only_releases(tmp_path, NOW + timedelta(days=1)) == 0


def test_without_any_good_run_staleness_counts_from_the_first_try(tmp_path):
    seed(tmp_path / "data", NOW - timedelta(days=4), status="failed")

    assert only_releases(tmp_path, NOW) == 1


def test_a_good_run_prints_what_it_found(tmp_path, capsys):
    http, _ = hosts_client()

    assert only_releases(tmp_path, NOW, http) == 0

    assert "releases: 1 librerías, 1 versiones nuevas" in capsys.readouterr().out


# --- build ---


def build_with_releases(tmp_path, *, ingest_at: datetime, build_at: datetime) -> Path:
    data, out = tmp_path / "data", tmp_path / "s"
    seed_downloads(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    http, _ = hosts_client()
    args = ["--data", str(data), "--catalog", str(catalog)]
    main(["ingest", "--only", "releases", *args], http=http, now=lambda: ingest_at)
    assert main(["build", *args, "--out", str(out)], now=lambda: build_at) == 0
    return out


def test_the_build_publishes_recent_releases_from_the_store(tmp_path):
    out = build_with_releases(tmp_path, ingest_at=NOW, build_at=NOW)

    page = (out / "en" / "releases" / "index.html").read_text()
    assert "1.0" in page and 'href="/en/library/fastapi/"' in page
    library = (out / "en" / "library" / "fastapi" / "index.html").read_text()
    assert "Latest version" in library


def test_the_build_window_comes_from_the_last_good_run_and_the_age_from_the_clock(tmp_path):
    out = build_with_releases(tmp_path, ingest_at=NOW, build_at=NOW + timedelta(days=4))

    page = (out / "en" / "releases" / "index.html").read_text()
    assert 'class="stale"' in page
    assert '<time datetime="2024-01-31">' in page


def test_without_a_good_run_the_build_has_no_releases_page(tmp_path):
    data, out = tmp_path / "data", tmp_path / "s"
    seed_downloads(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    seed(data, NOW, status="failed")

    args = ["build", "--data", str(data), "--catalog", str(catalog), "--out", str(out)]
    assert main(args, now=lambda: NOW) == 0

    assert not (out / "en" / "releases").exists()
