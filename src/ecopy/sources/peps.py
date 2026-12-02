"""Adaptador del índice de PEPs: número, título, estado, tipo y versiones de Python que nombra.

No guarda autores ni enlaces a discusiones: no se guardan identidades y el enlace se arma
desde el número.
"""

from __future__ import annotations

import re

import httpx

from ecopy.models import Pep, PepBatch
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.text import clean_text

URL = "https://peps.python.org/api/peps.json"
TITLE_MAX = 200
_MINOR = re.compile(r"(\d+)\.(\d+)(?:\.\d+)?")


def _versions(raw: str | None) -> str:
    """`"2.7.9, 3.4.3, 3.5"` → `"2.7,3.4,3.5"`; los tokens ilegibles se descartan."""
    minors = set()
    for token in (raw or "").split(","):
        match = _MINOR.fullmatch(token.strip())
        if match:
            minors.add((int(match[1]), int(match[2])))
    return ",".join(f"{major}.{minor}" for major, minor in sorted(minors))


def _pep(entry: dict) -> Pep:
    number = entry["number"]
    status, kind = entry["status"], entry["type"]
    if type(number) is not int or not isinstance(status, str) or not isinstance(kind, str):
        raise TypeError("campos con tipo inesperado")
    title = clean_text(entry["title"].replace("``", ""), TITLE_MAX)
    if title is None:
        raise ValueError(f"PEP {number} sin título")
    return Pep(number, title, status, kind, _versions(entry.get("python_version")))


class PepIndex:
    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def fetch(self) -> PepBatch:
        try:
            response = self._client.get(URL)
        except httpx.HTTPError as error:
            raise SourceError(f"peps: {error}") from error
        if response.status_code != 200:
            raise SourceError(f"peps: HTTP {response.status_code}")
        try:
            rows = tuple(_pep(entry) for entry in response.json().values())
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise MalformedResponse(f"peps: respuesta inesperada ({error})") from error
        return PepBatch("peps", rows)
