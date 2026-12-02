"""Adaptador de endoflife.date: ciclo de cada versión menor de Python y su último micro."""

from __future__ import annotations

import re
from datetime import date

import httpx

from ecopy.models import PythonCycle, PythonCycleBatch
from ecopy.sources.clickpy import MalformedResponse, SourceError

URL = "https://endoflife.date/api/v1/products/python/"
_VERSION = re.compile(r"\d+\.\d+")
_MICRO = re.compile(r"\d+\.\d+\.\d+")
_RELEASE_PAGE = re.compile(r"https://www\.python\.org/downloads/release/python-[0-9a-z]+/")


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def _cycle(entry: dict) -> PythonCycle:
    version = entry["name"]
    if not isinstance(version, str) or not _VERSION.fullmatch(version):
        raise ValueError(f"versión inesperada: {version!r}")
    latest = entry.get("latest") or {}
    micro = latest.get("name")
    if micro is not None and not (isinstance(micro, str) and _MICRO.fullmatch(micro)):
        raise ValueError(f"micro inesperado: {micro!r}")
    link = latest.get("link")
    url = link if isinstance(link, str) and _RELEASE_PAGE.fullmatch(link) else None
    return PythonCycle(
        version=version,
        released=_day(entry["releaseDate"]),
        bugfix_until=_day(entry.get("eoasFrom")),
        eol=_day(entry.get("eolFrom")),
        latest=micro,
        latest_date=_day(latest.get("date")),
        latest_url=url,
    )


class EndOfLife:
    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def python(self) -> PythonCycleBatch:
        try:
            response = self._client.get(URL)
        except httpx.HTTPError as error:
            raise SourceError(f"endoflife: {error}") from error
        if response.status_code != 200:
            raise SourceError(f"endoflife: HTTP {response.status_code}")
        try:
            rows = tuple(_cycle(entry) for entry in response.json()["result"]["releases"])
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise MalformedResponse(f"endoflife: respuesta inesperada ({error})") from error
        return PythonCycleBatch("endoflife", rows)
