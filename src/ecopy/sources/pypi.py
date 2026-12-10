"""Adaptador de PyPI: primera subida de un paquete, versiones recientes (RSS) y estado de cada una.

Del RSS se leen solo título (versión) y fecha; del JSON por versión, solo `info.yanked`. Los dos
traen datos personales (email del autor, README) que nunca se leen ni se guardan.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ElementTree
from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx

from ecopy.models import FeedEntry, VersionStatus
from ecopy.releases import clean_version
from ecopy.sources.clickpy import MalformedResponse, SourceError

_BASE = "https://pypi.org/pypi"
_RSS = "https://pypi.org/rss/project"

USER_AGENT = "ecopy (+https://github.com/AndresPampa/ecopy)"
"""PyPI pide un User-Agent que identifique al cliente (docs.pypi.org/api)."""

FEED_LIMIT = 1_000_000
"""El feed más grande medido (2026-12-10) pesa 22 KB."""
JSON_LIMIT = 5_000_000
"""El JSON por versión trae el README."""


class ProjectNotFound(SourceError):
    """PyPI no conoce el proyecto (404 en el feed)."""


class PyPI:
    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self.requests = 0
        self.invalid_versions = 0
        """Ítems del feed descartados porque su versión no pasa `clean_version`."""

    def first_upload(self, project: str) -> date | None:
        """Día UTC del archivo más viejo que PyPI todavía lista; None si no lista ninguno.

        Las versiones borradas no figuran: por eso un nombre puede tener descargas anteriores.
        """
        try:
            response = self._client.get(f"{_BASE}/{quote(project, safe='')}/json")
        except httpx.HTTPError as error:
            raise SourceError(f"pypi {project}: {error}") from error
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise SourceError(f"pypi {project}: HTTP {response.status_code}")
        try:
            releases = response.json()["releases"]
            uploads = [
                datetime.fromisoformat(item["upload_time_iso_8601"]).astimezone(UTC).date()
                for listed in releases.values()
                for item in listed
            ]
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise MalformedResponse(f"pypi {project}: respuesta inesperada") from error
        return min(uploads, default=None)

    def releases_feed(self, project: str) -> tuple[FeedEntry, ...]:
        """Versiones del RSS del proyecto (hasta 40), con su fecha UTC.

        Una versión repetida queda con su fecha más vieja; una que no pasa `clean_version` se
        descarta y suma a `invalid_versions`.
        """
        where = f"pypi rss {project}"
        status, body = self._get(f"{_RSS}/{quote(project, safe='')}/releases.xml", FEED_LIMIT)
        if status == 404:
            raise ProjectNotFound(f"{where}: HTTP 404")
        if status != 200:
            raise SourceError(f"{where}: HTTP {status}")
        if b"<!DOCTYPE" in body[:4096].upper():
            raise MalformedResponse(f"{where}: el feed trae DOCTYPE")
        try:
            root = ElementTree.fromstring(body)
        except ElementTree.ParseError as error:
            raise MalformedResponse(f"{where}: XML inválido") from error
        if root.tag != "rss":
            raise MalformedResponse(f"{where}: no es un RSS")
        found: dict[str, datetime] = {}
        for item in root.iter("item"):
            title, published = item.findtext("title"), item.findtext("pubDate")
            if not title or not published:
                raise MalformedResponse(f"{where}: ítem sin título o sin fecha")
            uploaded_at = _utc(published, where)
            version = clean_version(title.strip())
            if version is None:
                self.invalid_versions += 1
                continue
            found[version] = min(found.get(version, uploaded_at), uploaded_at)
        return tuple(FeedEntry(version, moment) for version, moment in found.items())

    def version_status(self, project: str, version: str) -> VersionStatus:
        """`yanked` o `available` según `info.yanked`; `removed` si PyPI ya no la tiene (404)."""
        where = f"pypi {project} {version}"
        url = f"{_BASE}/{quote(project, safe='')}/{quote(version, safe='')}/json"
        status, body = self._get(url, JSON_LIMIT)
        if status == 404:
            return "removed"
        if status != 200:
            raise SourceError(f"{where}: HTTP {status}")
        try:
            yanked = json.loads(body)["info"]["yanked"]
        except (ValueError, KeyError, TypeError) as error:
            raise MalformedResponse(f"{where}: respuesta inesperada") from error
        if type(yanked) is not bool:
            raise MalformedResponse(f"{where}: yanked no es booleano")
        return "yanked" if yanked else "available"

    def _get(self, url: str, limit: int) -> tuple[int, bytes]:
        """Status y cuerpo, leído por partes y cortado al pasar `limit` bytes ya descomprimidos
        (`Content-Length` sola no alcanza: no cuenta una bomba gzip)."""
        self.requests += 1
        try:
            with self._client.stream("GET", url, headers={"User-Agent": USER_AGENT}) as response:
                if response.status_code != 200:
                    return response.status_code, b""
                chunks, size = [], 0
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > limit:
                        raise MalformedResponse(f"{url}: más de {limit} bytes")
                    chunks.append(chunk)
        except httpx.HTTPError as error:
            raise SourceError(f"{url}: {error}") from error
        return 200, b"".join(chunks)


def _utc(text: str, where: str) -> datetime:
    """`pubDate` en UTC. `-0000` sale sin zona de `parsedate_to_datetime`: se fija UTC."""
    try:
        moment = parsedate_to_datetime(text)
    except (TypeError, ValueError) as error:
        raise MalformedResponse(f"{where}: fecha ilegible {text!r}") from error
    if moment.tzinfo is None:
        if "-0000" not in text:
            raise MalformedResponse(f"{where}: fecha sin zona {text!r}")
        return moment.replace(tzinfo=UTC)
    if moment.utcoffset() != timedelta(0):
        raise MalformedResponse(f"{where}: fecha fuera de UTC {text!r}")
    return moment.astimezone(UTC)
