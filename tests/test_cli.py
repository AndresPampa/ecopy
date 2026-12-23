"""CLI: la política de ingesta y el recorrido completo, de la fuente a las páginas."""

import hashlib
import json
import re
import subprocess
import threading
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pyarrow.parquet as pq
import pytest
import yaml

from ecopy.cli import main, make_server
from ecopy.models import (
    DailyDownload,
    DailyTotal,
    DownloadBatch,
    PypiTotalsBatch,
    PythonCycle,
    PythonCycleBatch,
    ReferenceReport,
    Run,
    SourceOutcome,
)
from ecopy.pipeline import star_part
from ecopy.store import Store
from ecopy.validate import MIN_CYCLES, MIN_PEPS

FIXTURE = Path(__file__).parent / "fixtures" / "clickpy" / "fastapi_2024-01.json"
NOW = datetime(2024, 2, 1, 1, 0, tzinfo=UTC)
TAG = re.compile(r"/\* ecopy:(\w+) \*/")
FIXTURES = Path(__file__).parent / "fixtures"

REFERENCE_HOSTS = {"peps.python.org", "endoflife.date", "pypi.org"}


def reference_payloads() -> dict[str, dict]:
    """Índice de PEPs y ciclos con el tamaño mínimo válido, sobre las fixtures reales."""
    peps = json.loads((FIXTURES / "peps" / "peps.json").read_text())
    template = peps["634"]
    for number in range(1000, 1000 + MIN_PEPS):
        peps[str(number)] = {**template, "number": number, "title": f"PEP {number}"}
    cycles = json.loads((FIXTURES / "endoflife" / "python.json").read_text())
    filler = [
        {**cycles["result"]["releases"][0], "name": f"1.{n}", "latest": None}
        for n in range(MIN_CYCLES)
    ]
    cycles["result"]["releases"] += filler
    return {"peps.python.org": peps, "endoflife.date": cycles}


def reference_response(request: httpx.Request, down: bool = False) -> httpx.Response:
    if request.url.host == "pypi.org":
        return pypi_response(request)
    if down:
        return httpx.Response(503)
    return httpx.Response(200, json=reference_payloads()[request.url.host])


EMPTY_FEED = b'<?xml version="1.0"?><rss version="2.0"><channel></channel></rss>'


def pypi_response(request: httpx.Request) -> httpx.Response:
    """Versiones recientes (8c): un feed vacío para cualquier librería."""
    return httpx.Response(200, content=EMPTY_FEED)


def test_version_command_reports_package_name_and_version():
    result = subprocess.run(["ecopy", "--version"], capture_output=True, text=True, check=False)

    assert result.returncode == 0
    assert result.stdout.strip() == "ecopy 0.1.0"


JANUARY = [date(2024, 1, day) for day in range(1, 32)]
DAILY_TOTAL = 10**9
# El replay no ejecuta SQL: los totales coherentes con la fixture real de `fastapi`.
SYNTHETIC = {
    "totals": ",".join(f"{day}:{DAILY_TOTAL}" for day in JANUARY) + "\n",
    "totals_checksums": f"31\t{31 * DAILY_TOTAL}\n",
    "python": f"2024-01-01\x1f3.12\x1f{31 * DAILY_TOTAL}\n",
    "python_checksums": f"{31 * DAILY_TOTAL}\n",
    "known": "fastapi\n",
}
SUMMARY = {"read_rows": "1", "total_rows_to_read": "1", "result_bytes": "1"}


def clickpy_answering(overrides=None) -> httpx.Client:
    exchanges = json.loads(FIXTURE.read_text())
    answers = {**SYNTHETIC, **(overrides or {})}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host in REFERENCE_HOSTS:
            return reference_response(request)
        sql = request.content.decode()
        tag = TAG.search(sql).group(1)
        if tag in exchanges and tag not in answers:
            recorded = exchanges[tag]
            headers = {"X-ClickHouse-Summary": json.dumps(recorded["summary"])}
            return httpx.Response(200, headers=headers, text=recorded["body"])
        body = answers[tag]
        if tag.startswith("python") and "project >= ''" not in sql:
            body = "0\n" if tag.endswith("checksums") else ""
        return httpx.Response(200, headers={"X-ClickHouse-Summary": json.dumps(SUMMARY)}, text=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def recorded_clickpy() -> httpx.Client:
    return clickpy_answering()


def ingest(data, http) -> int:
    return main(["ingest", "--project", "fastapi", "--data", str(data)], http=http, now=lambda: NOW)


def build(data, out) -> int:
    return main(["build", "--project", "fastapi", "--data", str(data), "--out", str(out)])


def test_ingest_and_build_produce_the_library_pages(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"

    assert ingest(data, recorded_clickpy()) == 0
    assert build(data, out) == 0

    english = (out / "en" / "library" / "fastapi" / "index.html").read_text()
    spanish = (out / "es" / "library" / "fastapi" / "index.html").read_text()
    assert "35,561,750" in english
    assert "35.561.750" in spanish
    assert "default-src 'none'" in (out / "_headers").read_text()
    downloads = next((data / "raw" / "clickpy" / "downloads_daily").rglob("*.parquet"))
    assert pq.read_table(downloads).to_pylist()[0]["acquisition"] == "backfill"
    assert (data / "raw" / "clickpy" / "pypi_total_daily").is_dir()
    assert (data / "raw" / "clickpy" / "python_minor_monthly").is_dir()


def test_ingesting_again_reobserves_and_writes_no_new_data(tmp_path):
    data = tmp_path / "data"
    assert ingest(data, recorded_clickpy()) == 0
    files = sorted(data.rglob("*.parquet"))

    args = ["ingest", "--project", "fastapi", "--data", str(data)]
    later = NOW + timedelta(hours=1)
    assert main(args, http=recorded_clickpy(), now=lambda: later) == 0

    assert sorted(data.rglob("*.parquet")) == files
    assert len(list((data / "runs").glob("*.json"))) == 2


def test_a_source_failure_exits_with_an_error_and_writes_nothing(tmp_path, capsys):
    data = tmp_path / "data"
    down = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(400, text="no")))

    assert ingest(data, down) == 1

    assert "ecopy:" in capsys.readouterr().err
    assert not list(data.rglob("*.parquet"))


def test_a_response_without_summary_is_recorded_as_a_failed_run(tmp_path, capsys):
    data = tmp_path / "data"
    bare = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, text="")))

    assert ingest(data, bare) == 1

    assert "ecopy:" in capsys.readouterr().err
    assert [run.status for run in Store(data).runs()] == ["failed"]
    assert not list(data.rglob("*.parquet"))


def test_building_without_data_exits_with_an_error(tmp_path, capsys):
    assert build(tmp_path / "data", tmp_path / "site") == 1

    assert "ingest" in capsys.readouterr().err


def test_serve_applies_the_csp_of_the_built_site(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    ingest(data, recorded_clickpy())
    build(data, out)

    server = make_server(out, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}/en/library/fastapi/"
        response = httpx.get(url, trust_env=False)
    finally:
        server.shutdown()
        server.server_close()

    assert response.status_code == 200
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize(
    ("path", "text"), [("/en/nope/", "Page not found"), ("/es/nada/", "Página no encontrada")]
)
def test_serve_answers_a_missing_page_with_the_site_404_in_its_language(tmp_path, path, text):
    data, out = tmp_path / "data", tmp_path / "site"
    ingest(data, recorded_clickpy())
    build(data, out)

    server = make_server(out, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}{path}"
        response = httpx.get(url, trust_env=False)
    finally:
        server.shutdown()
        server.server_close()

    assert response.status_code == 404
    assert text in response.text
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


def test_every_page_asks_for_each_local_asset_by_its_content_version(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    ingest(data, recorded_clickpy())
    build(data, out)

    pages = list(out.rglob("*.html"))
    references = {r for p in pages for r in re.findall(r'"(/static/[^"]*)"', p.read_text())}

    assert len(pages) > 3
    assert {"site.css", "theme.js", "favicon.svg"} <= {
        r.split("?")[0].removeprefix("/static/") for r in references
    }
    for reference in references:
        path, _, version = reference.partition("?v=")
        content = (out / path.lstrip("/")).read_bytes()
        assert version == hashlib.sha256(content).hexdigest()[:12], reference


def test_serve_tells_the_browser_to_revalidate_every_file(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    ingest(data, recorded_clickpy())
    build(data, out)

    server = make_server(out, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        responses = [httpx.get(base + p, trust_env=False) for p in ("/en/", "/static/site.css")]
    finally:
        server.shutdown()
        server.server_close()

    assert [r.headers.get("Cache-Control") for r in responses] == ["no-cache", "no-cache"]


def test_serve_requires_a_built_site(tmp_path):
    with pytest.raises(FileNotFoundError):
        make_server(tmp_path / "missing", port=0)


EMPTY = {
    "daily": "",
    "checksums": "",
    "totals": "\n",
    "totals_checksums": "0\t0\n",
    "python": "",
    "python_checksums": "0\n",
}


def empty_clickpy() -> httpx.Client:
    return clickpy_answering(EMPTY)


def test_an_unknown_package_exits_with_an_error(tmp_path, capsys):
    assert ingest(tmp_path / "data", empty_clickpy()) == 1

    assert "unknown_project" in capsys.readouterr().err


def test_a_known_package_without_new_days_is_not_an_error(tmp_path):
    data = tmp_path / "data"
    ingest(data, recorded_clickpy())
    later = datetime(2024, 2, 3, tzinfo=UTC)

    args = ["ingest", "--project", "fastapi", "--data", str(data)]
    assert main(args, http=empty_clickpy(), now=lambda: later) == 0


CATALOG_TAXONOMY = {
    "domains": [
        {
            "slug": "d",
            "en": "D",
            "es": "D",
            "categories": [{"slug": "web", "en": "Web", "es": "Web"}],
        }
    ],
    "tags": [],
}


def write_catalog(root, *projects: str, top=None, repos=None):
    root.mkdir(exist_ok=True)
    (root / "taxonomy.yaml").write_text(yaml.safe_dump(CATALOG_TAXONOMY))
    libraries = [{"project": p, "category": "web"} for p in projects]
    (root / "libraries.yaml").write_text(yaml.safe_dump(libraries))
    (root / "repos.yaml").write_text(
        yaml.safe_dump({"repos": {p: (repos or {}).get(p) for p in projects}})
    )
    (root / "top100.yaml").write_text(yaml.safe_dump(top or {"years": {}}))
    (root / "python_releases.yaml").write_text(
        yaml.safe_dump({"releases": [{"version": "3.12", "released": date(2023, 10, 2)}]})
    )
    return root


def test_without_project_flags_the_whole_catalog_is_ingested_and_built(tmp_path):
    data, out, catalog = (
        tmp_path / "data",
        tmp_path / "site",
        write_catalog(tmp_path / "c", "fastapi"),
    )
    options = ["--data", str(data), "--catalog", str(catalog)]

    assert main(["ingest", *options], http=recorded_clickpy(), now=lambda: NOW) == 0
    assert main(["build", *options, "--out", str(out)]) == 0

    assert (out / "en" / "library" / "fastapi" / "index.html").exists()


def test_a_package_without_data_is_skipped_when_building(tmp_path, capsys):
    data, out = tmp_path / "data", tmp_path / "site"
    ingest(data, recorded_clickpy())
    catalog = write_catalog(tmp_path / "c", "fastapi", "other")

    args = ["build", "--data", str(data), "--catalog", str(catalog), "--out", str(out)]
    assert main(args) == 0

    assert "other" in capsys.readouterr().err
    assert (out / "en" / "library" / "fastapi" / "index.html").exists()
    assert not (out / "en" / "library" / "other").exists()


def test_an_invalid_catalog_exits_with_its_problems(tmp_path, capsys):
    catalog = write_catalog(tmp_path / "c", "fastapi", top={"years": {2024: ["urllib3"]}})

    code = main(["build", "--data", str(tmp_path), "--catalog", str(catalog)])

    assert code == 1
    assert "urllib3" in capsys.readouterr().err


def test_a_rejected_run_rebuilds_the_previous_figures_with_the_notice(tmp_path, capsys):
    data, out = tmp_path / "data", tmp_path / "site"
    assert ingest(data, recorded_clickpy()) == 0
    collapsed = clickpy_answering(
        {"totals": "2024-02-01:1\n", "totals_checksums": "1\t1\n"},
    )
    next_day = datetime(2024, 2, 2, 1, tzinfo=UTC)

    args = ["ingest", "--project", "fastapi", "--data", str(data)]
    assert main(args, http=collapsed, now=lambda: next_day) == 1
    assert "volume" in capsys.readouterr().err
    assert build(data, out) == 0

    english = (out / "en" / "library" / "fastapi" / "index.html").read_text()
    spanish = (out / "es" / "library" / "fastapi" / "index.html").read_text()
    assert "Update failed" in english
    assert "Actualización fallida" in spanish
    assert "35,561,750" in english
    assert "2024-02-01" in english


def test_validate_reports_a_healthy_and_a_stale_store(tmp_path, capsys):
    data, catalog = tmp_path / "data", write_catalog(tmp_path / "c", "fastapi")
    ingest(data, recorded_clickpy())
    options = ["validate", "--data", str(data), "--catalog", str(catalog)]

    assert main(options, now=lambda: NOW) == 0
    later = datetime(2024, 3, 1, tzinfo=UTC)
    assert main(options, now=lambda: later) == 1

    assert "stale" in capsys.readouterr().err


def test_catalog_check_fails_for_a_package_the_source_does_not_have(tmp_path, capsys):
    catalog = write_catalog(tmp_path / "c", "fastapi", "tkinter")

    code = main(["catalog", "check", "--catalog", str(catalog)], http=recorded_clickpy())

    assert code == 1
    assert "tkinter" in capsys.readouterr().err


def test_catalog_refresh_writes_the_ranking(tmp_path, capsys):
    catalog = tmp_path / "c"
    catalog.mkdir()
    years = range(2017, 2025)

    def top(sql: str) -> str:
        wanted = re.search(r"IN \(([\d, ]+)\)", sql).group(1).split(", ")
        return "".join(f"{y}\t{p}\t1\n" for y in wanted for p in [f"p{i}" for i in range(100)])

    def handler(request: httpx.Request) -> httpx.Response:
        headers = {"X-ClickHouse-Summary": json.dumps(SUMMARY)}
        return httpx.Response(200, headers=headers, text=top(request.content.decode()))

    http = httpx.Client(transport=httpx.MockTransport(handler))
    code = main(["catalog", "refresh", "--catalog", str(catalog)], http=http, now=lambda: NOW)

    assert code == 0
    saved = yaml.safe_load((catalog / "top100.yaml").read_text())["years"]
    assert sorted(saved) == list(years)
    assert "100" in capsys.readouterr().out


def seed(store: Store, *, through: date = date(2024, 1, 15), category_project: str = "fastapi"):
    run = Run("seed", datetime(2024, 2, 1, tzinfo=UTC), "backfill")
    days = [date(2023, 6, 1), date(2023, 12, 31), through]
    store.append(
        DownloadBatch("clickpy", tuple(DailyDownload(category_project, d, 10) for d in days)), run
    )
    store.append(PypiTotalsBatch("clickpy", tuple(DailyTotal(d, 100) for d in days)), run)


def yearly_catalog(root, top=None):
    return write_catalog(root, "fastapi", top=top or {"years": {2023: ["fastapi"]}})


def test_a_closed_year_not_yet_frozen_is_published_as_provisional(tmp_path, capsys):
    data, out = tmp_path / "data", tmp_path / "s"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")

    code = main(["build", "--data", str(data), "--catalog", str(catalog), "--out", str(out)])

    assert code == 0
    assert "ecopy freeze" in capsys.readouterr().err
    english = (out / "en" / "year" / "2023" / "index.html").read_text()
    spanish = (out / "es" / "year" / "2023" / "index.html").read_text()
    assert "Provisional close" in english and "Cierre provisional" in spanish
    assert not (data / "frozen").exists()


def test_a_provisional_year_is_flagged_for_github_actions(tmp_path, capsys, monkeypatch):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    main(["build", "--data", str(data), "--catalog", str(catalog), "--out", str(tmp_path / "s")])

    assert re.search(r"^::warning title=.*::.*2023.*ecopy freeze", capsys.readouterr().out, re.M)


def test_outside_github_actions_there_is_no_workflow_command(tmp_path, capsys, monkeypatch):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    main(["build", "--data", str(data), "--catalog", str(catalog), "--out", str(tmp_path / "s")])

    assert "::warning" not in capsys.readouterr().out


def test_the_frozen_file_never_stores_the_provisional_mark(tmp_path):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")

    main(["freeze", "--data", str(data), "--catalog", str(catalog)])

    saved = json.loads((data / "frozen" / "year=2023" / "methodology=1.json").read_text())
    assert "provisional" not in saved


def test_a_frozen_year_is_not_marked_provisional(tmp_path):
    data, out = tmp_path / "data", tmp_path / "s"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    options = ["--data", str(data), "--catalog", str(catalog)]
    main(["freeze", *options])

    main(["build", *options, "--out", str(out)])

    assert "Provisional close" not in (out / "en" / "year" / "2023" / "index.html").read_text()
    assert "Provisional close" not in (out / "en" / "year" / "2024" / "index.html").read_text()


def test_freezing_lets_a_full_build_write_every_year(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    options = ["--data", str(data), "--catalog", str(catalog)]

    assert main(["freeze", *options]) == 0
    assert main(["build", *options, "--out", str(out)]) == 0

    assert (data / "frozen" / "year=2023" / "methodology=1.json").exists()
    assert not (data / "frozen" / "year=2024").exists()
    assert (out / "en" / "year" / "2023" / "index.html").exists()
    assert (out / "es" / "year" / "2024" / "index.html").exists()
    assert (out / "en" / "index.html").exists()


def test_freezing_twice_is_harmless_and_keeps_the_file(tmp_path, capsys):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    options = ["freeze", "--data", str(data), "--catalog", str(catalog)]
    main(options)
    frozen = data / "frozen" / "year=2023" / "methodology=1.json"
    before = frozen.read_bytes()

    assert main(options) == 0

    assert frozen.read_bytes() == before
    assert "0 años" in capsys.readouterr().out


def test_a_frozen_year_does_not_change_when_the_catalog_does(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    main(["freeze", "--data", str(data), "--catalog", str(catalog)])
    (catalog / "top100.yaml").write_text(yaml.safe_dump({"years": {2023: []}}))
    frozen = (data / "frozen" / "year=2023" / "methodology=1.json").read_bytes()

    main(["build", "--data", str(data), "--catalog", str(catalog), "--out", str(out)])

    assert (data / "frozen" / "year=2023" / "methodology=1.json").read_bytes() == frozen


def test_freezing_needs_the_ranking_of_the_year(tmp_path, capsys):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c", top={"years": {}})

    assert main(["freeze", "--data", str(data), "--catalog", str(catalog)]) == 1

    assert "catalog refresh" in capsys.readouterr().err


def test_catalog_refresh_reads_again_only_the_years_not_yet_frozen(tmp_path):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    main(["freeze", "--data", str(data), "--catalog", str(catalog)])
    asked = []

    def handler(request: httpx.Request) -> httpx.Response:
        wanted = re.search(r"IN \(([\d, ]+)\)", request.content.decode()).group(1).split(", ")
        asked.extend(int(y) for y in wanted)
        body = "".join(f"{y}\tp{i}\t1\n" for y in wanted for i in range(100))
        return httpx.Response(200, headers={"X-ClickHouse-Summary": json.dumps(SUMMARY)}, text=body)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    options = ["catalog", "refresh", "--catalog", str(catalog), "--data", str(data)]
    later = datetime(2025, 1, 2, tzinfo=UTC)

    assert main(options, http=http, now=lambda: later) == 0
    assert 2023 not in asked and 2024 in asked


def test_a_single_project_build_writes_no_year_pages(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    seed(Store(data))

    args = ["build", "--project", "fastapi", "--data", str(data), "--out", str(out)]
    assert main(args) == 0

    assert not (out / "en" / "year").exists()


def test_a_dormant_package_uses_the_same_as_of_as_the_rest(tmp_path):
    data, out = tmp_path / "data", tmp_path / "site"
    run = Run("seed", datetime(2024, 4, 1, tzinfo=UTC), "backfill")
    rows = (
        DailyDownload("old", date(2024, 1, 10), 1),
        DailyDownload("alive", date(2024, 3, 31), 1),
    )
    Store(data).append(DownloadBatch("clickpy", rows), run)
    args = [
        "build",
        "--project",
        "old",
        "--project",
        "alive",
        "--data",
        str(data),
        "--out",
        str(out),
    ]

    assert main(args) == 0

    assert ">2024-03<" in (out / "en" / "library" / "old" / "index.html").read_text()


WEEK = int(datetime(2024, 1, 7, tzinfo=UTC).timestamp())


def github() -> tuple[httpx.Client, list[httpx.Request]]:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.path.endswith("/history"):
            return httpx.Response(200, json=[{"week": WEEK, "total": 7, "days": [7] + [0] * 6}])
        return httpx.Response(200, json={"full_name": "fastapi/fastapi", "stargazers_count": 7})

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def stars(catalog, data, http, *extra) -> int:
    return main(
        ["stars", "--catalog", str(catalog), "--data", str(data), *extra],
        http=http,
        now=lambda: NOW,
        sleep=lambda _: None,
    )


def test_stars_uses_the_token_and_saves_the_history(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "s3cret")
    catalog = write_catalog(tmp_path / "c", "fastapi", repos={"fastapi": "fastapi/fastapi"})
    client, calls = github()

    assert stars(catalog, tmp_path / "d", client) == 0

    assert calls[0].headers["authorization"] == "Bearer s3cret"
    assert Store(tmp_path / "d").backfilled_repos() == {"fastapi/fastapi"}
    output = capsys.readouterr()
    assert "1 con historia completa" in output.out
    assert "s3cret" not in output.out + output.err


def test_without_a_token_stars_warns_and_caps_its_requests(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    names = [f"p{i}" for i in range(40)]
    catalog = write_catalog(tmp_path / "c", *names, repos={n: f"o/{n}" for n in names})
    client, calls = github()

    assert stars(catalog, tmp_path / "d", client, "--budget", "4000") == 0

    assert len(calls) == 50
    assert "GITHUB_TOKEN" in capsys.readouterr().err


def test_stars_can_be_limited_to_repos_of_the_catalog(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    catalog = write_catalog(tmp_path / "c", "fastapi", repos={"fastapi": "fastapi/fastapi"})

    assert stars(catalog, tmp_path / "d", github()[0], "--repo", "no/such") == 1

    assert "no/such" in capsys.readouterr().err


def test_a_star_run_does_not_change_the_last_update_of_the_site(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    catalog = write_catalog(tmp_path / "c", "fastapi", repos={"fastapi": "fastapi/fastapi"})

    stars(catalog, tmp_path / "d", github()[0])

    assert Store(tmp_path / "d").runs() == ()


def test_a_full_build_writes_the_catalog_pages_and_shows_the_stars(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    data = tmp_path / "d"
    catalog = yearly_catalog(tmp_path / "c")
    (catalog / "repos.yaml").write_text(yaml.safe_dump({"repos": {"fastapi": "fastapi/fastapi"}}))
    seed(Store(data))
    assert main(["freeze", "--catalog", str(catalog), "--data", str(data)]) == 0
    stars(catalog, data, github()[0])
    out = tmp_path / "site"

    assert main(["build", "--catalog", str(catalog), "--data", str(data), "--out", str(out)]) == 0

    assert (out / "en" / "library" / "index.html").exists()
    assert (out / "en" / "compare" / "index.html").exists()
    assert (out / "es" / "python" / "index.html").exists()
    assert (out / "en" / "category" / "web" / "index.html").exists()
    assert (out / "data" / "library" / "fastapi.json").exists()
    assert "7 stars in fastapi/fastapi" in (out / "en/library/fastapi/index.html").read_text()


def test_a_shared_repo_lists_only_the_other_packages(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    data, out = tmp_path / "d", tmp_path / "site"
    repos = {"fastapi": "fastapi/fastapi", "flask": "fastapi/fastapi"}
    catalog = write_catalog(tmp_path / "c", "fastapi", "flask", repos=repos)
    run = Run("seed", datetime(2024, 2, 1, tzinfo=UTC), "backfill")
    rows = tuple(DailyDownload(p, date(2024, 1, 15), 10) for p in ("fastapi", "flask"))
    Store(data).append(DownloadBatch("clickpy", rows), run)
    Store(data).append(PypiTotalsBatch("clickpy", (DailyTotal(date(2024, 1, 15), 100),)), run)
    stars(catalog, data, github()[0])

    assert main(["build", "--catalog", str(catalog), "--data", str(data), "--out", str(out)]) == 0

    html = (out / "en" / "library" / "fastapi" / "index.html").read_text()
    shared = html[html.index("also publishes") :]
    assert 'href="/en/library/flask/"' in shared[:200]
    assert 'href="/en/library/fastapi/"' not in shared[:200]


def test_each_half_of_the_stars_takes_its_own_repos_and_both_take_all(tmp_path, monkeypatch):
    """2026-12-23: dos corridas por semana (lunes y jueves), cada una con la mitad de los repos,
    para que cada una quede bajo las 1.000 consultas por hora del GITHUB_TOKEN."""
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    names = [f"p{i}" for i in range(40)]
    catalog = write_catalog(tmp_path / "c", *names, repos={n: f"o/{n}" for n in names})
    taken = {}
    for part in ("1", "2"):
        client, calls = github()
        assert stars(catalog, tmp_path / part, client, "--part", part) == 0
        taken[part] = {c.url.path.split("/")[3] for c in calls}

    assert taken["1"] and taken["2"]
    assert taken["1"].isdisjoint(taken["2"])
    assert taken["1"] | taken["2"] == set(names)
    assert taken["1"] == {n for n in names if star_part(f"o/{n}") == 1}


def test_the_half_of_a_repo_does_not_depend_on_the_rest_of_the_catalog():
    assert star_part("astral-sh/uv") == star_part("astral-sh/uv")
    assert star_part("Astral-Sh/UV") == star_part("astral-sh/uv")
    assert {star_part(f"o/r{i}") for i in range(20)} == {1, 2}


def test_the_half_of_known_repos_is_pinned_so_a_refactor_cannot_skip_or_repeat_a_week():
    """Cambiar la fórmula movería repos de lunes a jueves: una semana sin dato o con dos."""
    pinned = {"astral-sh/uv": 1, "numpy/numpy": 1, "pallets/flask": 2, "django/django": 2}
    assert {repo: star_part(repo) for repo in pinned} == pinned


def test_stars_stops_and_saves_when_its_time_runs_out(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    catalog = write_catalog(tmp_path / "c", "fastapi", repos={"fastapi": "fastapi/fastapi"})
    client, calls = github()

    assert stars(catalog, tmp_path / "d", client, "--max-minutes", "0") == 0

    assert calls == []
    out = capsys.readouterr().out
    assert "1 pendientes" in out
    assert "se detuvo (rate_limited)" in out


def test_catalog_starts_writes_the_series_starts_from_pypi(tmp_path, capsys):
    data, catalog = tmp_path / "data", write_catalog(tmp_path / "c", "fastapi")
    seed(Store(data))

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/pypi/fastapi/json"
        upload = {"upload_time_iso_8601": "2024-01-10T00:00:00.000000Z"}
        return httpx.Response(200, json={"releases": {"1": [upload]}})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    code = main(["catalog", "starts", "--catalog", str(catalog), "--data", str(data)], http=http)

    assert code == 0
    saved = yaml.safe_load((catalog / "series_start.yaml").read_text())
    assert saved == {"starts": {"fastapi": date(2024, 1, 10)}}
    assert "fastapi" in capsys.readouterr().out


# --- Fuentes de referencia (PEPs, endoflife.date) ---


def options(tmp_path) -> list[str]:
    catalog = write_catalog(tmp_path / "c", "fastapi")
    return ["--data", str(tmp_path / "data"), "--catalog", str(catalog)]


def clickpy_down_reference_up() -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host in REFERENCE_HOSTS:
            return reference_response(request)
        return httpx.Response(400, text="no")

    return httpx.Client(transport=httpx.MockTransport(handler))


def reference_down() -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda r: reference_response(r, down=True)))


def test_a_full_ingest_also_captures_peps_and_cycles(tmp_path):
    assert main(["ingest", *options(tmp_path)], http=recorded_clickpy(), now=lambda: NOW) == 0

    store = Store(tmp_path / "data")
    assert store.peps()[634].python_versions == "3.10"
    assert store.python_cycles()["3.15"].latest == "3.15.2"
    assert len(store.runs()) == 1


def test_reference_is_captured_even_when_clickpy_fails(tmp_path):
    code = main(["ingest", *options(tmp_path)], http=clickpy_down_reference_up(), now=lambda: NOW)

    assert code == 1
    assert Store(tmp_path / "data").peps()


def test_only_reference_skips_clickpy_and_the_site_status(tmp_path):
    args = ["ingest", "--only", "reference", *options(tmp_path)]

    assert main(args, http=clickpy_down_reference_up(), now=lambda: NOW) == 0

    store = Store(tmp_path / "data")
    assert store.peps()
    assert store.runs() == ()
    assert not (tmp_path / "data" / "raw" / "clickpy").exists()


def test_a_development_ingest_of_some_projects_skips_reference(tmp_path):
    args = ["ingest", "--project", "fastapi", "--data", str(tmp_path / "data")]

    assert main(args, http=recorded_clickpy(), now=lambda: NOW) == 0

    assert Store(tmp_path / "data").reference_runs() == ()


def seed_good_run(data, when: datetime) -> None:
    ok = SourceOutcome("ok", (), 0, 0)
    report = ReferenceReport(f"{when:%Y%m%dT%H%M%SZ}", when, {"peps": ok, "endoflife": ok})
    Store(data).record_reference_run(report)


def test_a_reference_failure_is_only_a_warning_within_seven_days(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    args = ["ingest", "--only", "reference", *options(tmp_path)]
    seed_good_run(tmp_path / "data", NOW - timedelta(days=7))

    assert main(args, http=reference_down(), now=lambda: NOW) == 0

    out = capsys.readouterr()
    assert "::warning title=Fuente de referencia::" in out.out
    assert "peps" in out.err


def test_more_than_seven_days_without_a_good_capture_fails_the_run(tmp_path, capsys):
    args = ["ingest", "--only", "reference", *options(tmp_path)]
    seed_good_run(tmp_path / "data", NOW - timedelta(days=7, minutes=1))

    assert main(args, http=reference_down(), now=lambda: NOW) == 1

    assert "sin captura buena hace más de 7 días: endoflife, peps" in capsys.readouterr().err


def test_versions_with_a_full_cycle_in_the_yaml_are_required_from_endoflife(tmp_path, capsys):
    catalog = write_catalog(tmp_path / "c", "fastapi")
    releases = [
        {"version": "3.9", "released": date(2020, 10, 5), "end_of_life": date(2025, 10, 31)}
    ]
    (catalog / "python_releases.yaml").write_text(yaml.safe_dump({"releases": releases}))
    args = [
        "ingest",
        "--only",
        "reference",
        "--data",
        str(tmp_path / "data"),
        "--catalog",
        str(catalog),
    ]

    assert main(args, http=recorded_clickpy(), now=lambda: datetime(2026, 11, 30, tzinfo=UTC)) == 0

    assert "reference_missing" in capsys.readouterr().err
    assert Store(tmp_path / "data").python_cycles() == {}


def test_build_warns_when_endoflife_contradicts_the_yaml(tmp_path, capsys, monkeypatch):
    data = tmp_path / "data"
    seed(Store(data))
    catalog = yearly_catalog(tmp_path / "c")
    releases = [
        {"version": "3.12", "released": date(2023, 10, 2), "end_of_life": date(2028, 10, 31)}
    ]
    (catalog / "python_releases.yaml").write_text(yaml.safe_dump({"releases": releases}))
    later = PythonCycle("3.12", date(2023, 10, 2), None, date(2028, 11, 30), None, None, None)
    Store(data).append(PythonCycleBatch("endoflife", (later,)), Run("c", NOW, "observed"))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    args = ["build", "--data", str(data), "--catalog", str(catalog), "--out", str(tmp_path / "s")]
    assert main(args, now=lambda: NOW) == 0

    captured = capsys.readouterr()
    assert (
        "3.12: fin de soporte 2028-10-31 en el YAML, 2028-11-30 en endoflife.date" in captured.err
    )
    assert "::warning title=Python::3.12: fin de soporte" in captured.out
