"""Adaptador de endoflife.date para Python: enriquece `python_releases.yaml`, no lo reemplaza."""

import json
from datetime import date
from pathlib import Path

import httpx
import pytest

from ecopy.models import PythonCycle
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.sources.endoflife import EndOfLife

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "endoflife" / "python.json").read_text())


def source(answer) -> EndOfLife:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://endoflife.date/api/v1/products/python/"
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    return EndOfLife(httpx.Client(transport=httpx.MockTransport(handler)))


def by_version(answer) -> dict[str, PythonCycle]:
    batch = source(answer).python()
    assert batch.source == "endoflife"
    return {row.version: row for row in batch.rows}


def with_release(**changes) -> dict:
    [release] = [r for r in FIXTURE["result"]["releases"] if r["name"] == "3.15"]
    return {"result": {"releases": [{**release, **changes}]}}


def test_each_cycle_keeps_dates_and_latest_micro():
    assert by_version(FIXTURE)["3.15"] == PythonCycle(
        "3.15",
        released=date(2026, 10, 9),
        bugfix_until=date(2028, 10, 9),
        eol=date(2031, 10, 31),
        latest="3.15.2",
        latest_date=date(2026, 10, 25),
        latest_url="https://www.python.org/downloads/release/python-3152/",
    )


def test_a_cycle_without_bugfix_date_keeps_it_empty():
    assert by_version(FIXTURE)["2.1"].bugfix_until is None


@pytest.mark.parametrize(
    "link",
    [
        "https://evil.example/downloads/release/python-3152/",
        "http://www.python.org/downloads/release/python-3152/",
        "https://www.python.org/downloads/release/python-3152/?x=<script>",
        None,
    ],
)
def test_a_latest_link_outside_python_org_releases_is_dropped(link):
    latest = {"name": "3.15.2", "date": "2026-10-25", "link": link}

    assert by_version(with_release(latest=latest))["3.15"].latest_url is None


def test_a_cycle_without_latest_keeps_the_dates():
    cycle = by_version(with_release(latest=None))["3.15"]

    assert (cycle.latest, cycle.latest_date, cycle.eol) == (None, None, date(2031, 10, 31))


@pytest.mark.parametrize(
    "broken",
    [
        with_release(releaseDate="9 de octubre"),
        with_release(name="3.15; DROP"),
        {"result": {}},
        {"releases": []},
    ],
)
def test_an_unexpected_shape_is_a_malformed_response(broken):
    with pytest.raises(MalformedResponse):
        source(broken).python()


def test_an_http_error_is_a_source_error():
    with pytest.raises(SourceError):
        source(httpx.Response(500)).python()
