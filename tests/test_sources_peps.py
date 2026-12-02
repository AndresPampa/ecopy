"""Adaptador del índice de PEPs (peps.python.org/api/peps.json)."""

import json
from pathlib import Path

import httpx
import pytest

from ecopy.models import Pep
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.sources.peps import PepIndex

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "peps" / "peps.json").read_text())


def index(answer) -> PepIndex:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://peps.python.org/api/peps.json"
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    return PepIndex(httpx.Client(transport=httpx.MockTransport(handler)))


def by_number(answer) -> dict[int, Pep]:
    batch = index(answer).fetch()
    assert batch.source == "peps"
    return {row.number: row for row in batch.rows}


def test_each_pep_keeps_number_title_status_type_and_versions():
    assert by_number(FIXTURE)[634] == Pep(
        634, "Structural Pattern Matching: Specification", "Final", "Standards Track", "3.10"
    )


def test_several_versions_become_sorted_minor_versions():
    assert by_number(FIXTURE)[476].python_versions == "2.7,3.4,3.5"


def test_a_pep_without_version_has_an_empty_list():
    assert by_number(FIXTURE)[8].python_versions == ""


def test_unreadable_version_tokens_are_dropped():
    entry = {**FIXTURE["634"], "python_version": "3.x, , 3.12, py3.11, 3.10"}

    assert by_number({"634": entry})[634].python_versions == "3.10,3.12"


def test_rst_literals_are_removed_from_titles():
    assert by_number(FIXTURE)[223].title == "Change the Meaning of \\x Escapes"


def test_titles_lose_invisible_characters():
    entry = {**FIXTURE["634"], "title": "Pattern‮ Matching\n"}

    assert by_number({"634": entry})[634].title == "Pattern Matching"


@pytest.mark.parametrize(
    "broken",
    [
        {"634": {**FIXTURE["634"], "status": None}},
        {"634": {k: v for k, v in FIXTURE["634"].items() if k != "title"}},
        {"634": {**FIXTURE["634"], "title": "​"}},
        {"634": {**FIXTURE["634"], "number": "634"}},
        ["not", "a", "mapping"],
    ],
)
def test_an_unexpected_shape_is_a_malformed_response(broken):
    with pytest.raises(MalformedResponse):
        index(broken).fetch()


def test_an_http_error_is_a_source_error():
    with pytest.raises(SourceError):
        index(httpx.Response(503)).fetch()


def test_a_network_failure_is_a_source_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout", request=request)

    with pytest.raises(SourceError):
        PepIndex(httpx.Client(transport=httpx.MockTransport(handler))).fetch()
