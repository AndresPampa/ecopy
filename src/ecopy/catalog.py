"""Catálogo: librerías curadas, taxonomía y top 100 anual, validados al cargar."""

from __future__ import annotations

import ast
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Protocol

import yaml

FIRST_RANKED_YEAR = 2017
"""Primer año completo en la fuente (spike S1)."""

_HEADER = """\
# Generado por `ecopy catalog refresh`: no editar a mano.
# Los años cerrados quedan fijos; revisar por diff lo que entra en el año en curso.
"""


class CatalogError(Exception):
    """El catálogo no es válido; `problems` los lista todos."""

    def __init__(self, problems: Sequence[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = list(problems)


@dataclass(frozen=True)
class Library:
    project: str
    category: str
    tags: tuple[str, ...]
    repo: str | None
    renamed_from: str | None
    calver: bool = False
    """Versiona por fecha con primer número menor que 2000 (`versioning: calver`): sus versiones
    no se clasifican como mayor, menor o parche."""


@dataclass(frozen=True)
class Domain:
    slug: str
    categories: tuple[str, ...]


@dataclass(frozen=True)
class PythonRelease:
    version: str
    released: date
    end_of_life: date | None


@dataclass(frozen=True)
class PythonHighlight:
    """Novedad curada de una versión, con su fuente: un PEP o una sección del "What's New"."""

    version: str
    pep: int | None
    whatsnew: str | None
    title: Mapping[str, str]
    summary: Mapping[str, str]

    @property
    def url(self) -> str:
        if self.pep is not None:
            return f"https://peps.python.org/pep-{self.pep:04d}/"
        return f"https://docs.python.org/3/whatsnew/{self.version}.html#{self.whatsnew}"


_ANCHOR = re.compile(r"[a-z0-9-]+")
_MARKUP = set("`<>")
"""Marcas que alguien escribiría esperando formato. `[]` y `*` quedan: son sintaxis de Python."""
HIGHLIGHT_LIMITS = {"title": 80, "summary": 240}


def _texts(
    entry: dict, field: str, where: str, problems: list[str], limits: Mapping[str, int]
) -> dict[str, str]:
    texts = entry.get(field) or {}
    for lang in ("en", "es"):
        text = texts.get(lang)
        if not isinstance(text, str) or not text.strip():
            problems.append(f"{where}: falta {field} en {lang}")
        elif _MARKUP & set(text):
            problems.append(f"{where}: {field} en {lang} tiene que ser texto plano")
        elif len(text) > limits[field]:
            problems.append(f"{where}: {field} en {lang} es demasiado largo")
    return {lang: texts.get(lang, "") for lang in ("en", "es")}


def _read_highlights(
    path: Path, versions: set[str], problems: list[str]
) -> tuple[PythonHighlight, ...]:
    """Destacados por versión; el archivo es opcional."""
    if not path.exists():
        return ()
    found = []
    for number, entry in enumerate((_read(path, problems) or {}).get("highlights") or [], 1):
        version = str(entry.get("version"))
        where = f"destacado {number} ({version})"
        if version not in versions:
            problems.append(f"{where}: la versión {version} no está en python_releases.yaml")
        source = entry.get("source") or {}
        pep, anchor = source.get("pep"), source.get("whatsnew")
        valid_pep = type(pep) is int and pep > 0 and anchor is None
        valid_anchor = pep is None and isinstance(anchor, str) and _ANCHOR.fullmatch(anchor)
        if not (valid_pep or valid_anchor):
            problems.append(f"{where}: la fuente tiene que ser un PEP o un ancla del What's New")
        title = _texts(entry, "title", where, problems, HIGHLIGHT_LIMITS)
        summary = _texts(entry, "summary", where, problems, HIGHLIGHT_LIMITS)
        found.append(PythonHighlight(version, pep, anchor, title, summary))
    return tuple(found)


@dataclass(frozen=True)
class LibraryGuide:
    """Para qué sirve una librería, qué resuelve, por qué conviene y un ejemplo corto."""

    project: str
    use: Mapping[str, str]
    solves: Mapping[str, str]
    why: Mapping[str, str]
    example: str
    docs: str | None


GUIDE_LIMITS = {"use": 240, "solves": 240, "why": 240}
EXAMPLE_LINES = 20
EXAMPLE_WIDTH = 79
_DOCS = re.compile(r"https://[A-Za-z0-9.-]+(?:/[A-Za-z0-9._~/#-]*)?")


def _check_example(code: str, where: str, problems: list[str]) -> None:
    if "\t" in code:
        problems.append(f"{where}: el ejemplo usa tabulaciones")
    lines = code.splitlines()
    if len(lines) > EXAMPLE_LINES:
        problems.append(f"{where}: el ejemplo tiene más de {EXAMPLE_LINES} líneas")
    if any(len(line) > EXAMPLE_WIDTH for line in lines):
        problems.append(f"{where}: el ejemplo tiene líneas de más de {EXAMPLE_WIDTH} caracteres")
    try:
        ast.parse(code)
    except SyntaxError:
        problems.append(f"{where}: el ejemplo no es Python válido")


def _read_guides(path: Path, projects: set[str], problems: list[str]) -> dict[str, LibraryGuide]:
    """Guías curadas por librería; el archivo es opcional."""
    if not path.exists():
        return {}
    found: dict[str, LibraryGuide] = {}
    for number, entry in enumerate((_read(path, problems) or {}).get("guides") or [], 1):
        project = str(entry.get("project"))
        where = f"guía {number} ({project})"
        if project not in projects:
            problems.append(f"{where}: {project} está fuera del catálogo")
        if project in found:
            problems.append(f"{where}: guía duplicada")
        texts = {
            field: _texts(entry, field, where, problems, GUIDE_LIMITS) for field in GUIDE_LIMITS
        }
        example = entry.get("example")
        if not isinstance(example, str) or not example.strip():
            problems.append(f"{where}: falta el ejemplo")
            example = ""
        else:
            example = example.strip("\n")
            _check_example(example, where, problems)
        docs = entry.get("docs")
        if docs is not None and not (isinstance(docs, str) and _DOCS.fullmatch(docs)):
            problems.append(f"{where}: la documentación tiene que ser un enlace https simple")
        found[project] = LibraryGuide(project, example=example, docs=docs, **texts)
    return found


_STARTS_HEADER = """\
# Generado por `ecopy catalog starts`: no editar a mano; revisar por diff.
# Primera versión que sigue en PyPI, solo para los nombres que antes de esa fecha tuvieron
# menos de {trace} descargas por día con datos: son versiones borradas o un nombre reusado.
# Con más volumen que eso, lo anterior se toma como historia real y la serie no se recorta.
"""

TRACE_DAILY = 100
"""Promedio diario por debajo del cual lo anterior a la primera versión vigente es un rastro."""


_EXCLUDED_KEYS = {"repo_id", "reason"}


def _read_excluded(path: Path, problems: list[str]) -> frozenset[int]:
    """Repos que Descubrir no muestra, por `repo_id` (sobrevive a renombres); opcional."""
    if not path.exists():
        return frozenset()
    found: set[int] = set()
    for number, entry in enumerate((_read(path, problems) or {}).get("excluded") or [], 1):
        where = f"repos_excluded.yaml, entrada {number}"
        if not isinstance(entry, dict):
            problems.append(f"{where}: se esperaba repo_id y reason")
            continue
        if extra := set(entry) - _EXCLUDED_KEYS:
            problems.append(f"{where}: clave desconocida {sorted(extra)}")
        repo_id = entry.get("repo_id")
        if type(repo_id) is not int or repo_id <= 0:
            problems.append(f"{where}: repo_id tiene que ser un entero positivo")
            continue
        reason = entry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            problems.append(f"{where}: falta reason")
        if repo_id in found:
            problems.append(f"{where}: repo_id {repo_id} repetido")
        found.add(repo_id)
    return frozenset(found)


class _UploadSource(Protocol):
    def first_upload(self, project: str) -> date | None: ...


class _TopSource(Protocol):
    def top_projects(self, years: Sequence[int], n: int = 100) -> Any: ...


def _read(path: Path, problems: list[str]) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"falta el archivo {path.name}")
    except yaml.YAMLError as error:
        problems.append(f"{path.name} no es YAML válido: {error}")
    return None


def _check_entry(kind: str, entry: dict, seen: set[str], problems: list[str]) -> None:
    slug = entry.get("slug", "?")
    if slug in seen:
        problems.append(f"{kind} con slug duplicado: {slug}")
    seen.add(slug)
    for lang in ("en", "es"):
        if not entry.get(lang):
            problems.append(f"{kind} {slug}: falta la etiqueta {lang}")


def _read_taxonomy(
    data: dict, problems: list[str]
) -> tuple[dict[str, str], tuple[str, ...], dict[str, dict[str, str]], tuple[Domain, ...]]:
    """Devuelve categoría → dominio, los tags, las etiquetas por slug y el árbol, en orden."""
    labels: dict[str, dict[str, str]] = {}
    domains: set[str] = set()
    categories: set[str] = set()
    tags: set[str] = set()
    domain_of: dict[str, str] = {}
    for domain in data.get("domains", []):
        _check_entry("dominio", domain, domains, problems)
        labels[domain.get("slug", "?")] = {k: domain.get(k, "") for k in ("en", "es")}
        for category in domain.get("categories", []):
            _check_entry("categoría", category, categories, problems)
            domain_of[category["slug"]] = domain["slug"]
            labels[category["slug"]] = {k: category.get(k, "") for k in ("en", "es")}
    tree = tuple(
        Domain(d["slug"], tuple(c["slug"] for c in d.get("categories", [])))
        for d in data.get("domains", [])
    )
    vocabulary = []
    for tag in data.get("tags", []):
        _check_entry("tag", tag, tags, problems)
        labels[tag.get("slug", "?")] = {k: tag.get(k, "") for k in ("en", "es")}
        vocabulary.append(tag.get("slug", "?"))
    return domain_of, tuple(vocabulary), labels, tree


_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9._-]*")


def _read_repos(data: dict, projects: set[str], problems: list[str]) -> dict[str, str | None]:
    """Un valor por paquete del catálogo: `owner/name`, o None si se revisó y no tiene GitHub."""
    repos: dict[str, str | None] = data.get("repos") or {}
    problems.extend(f"{p}: falta en repos.yaml" for p in sorted(projects - set(repos)))
    problems.extend(f"{p}: está en repos.yaml sin catalogar" for p in sorted(set(repos) - projects))
    problems.extend(
        f"{p}: repo inválido {r!r}"
        for p, r in sorted(repos.items())
        if r is not None and not _REPO.fullmatch(r)
    )
    return repos


def _read_starts(path: Path, projects: set[str], problems: list[str]) -> dict[str, date]:
    """Inicio de serie por paquete; el archivo es opcional y solo lista los que se recortan."""
    if not path.exists():
        return {}
    starts: dict = (_read(path, problems) or {}).get("starts") or {}
    problems.extend(
        f"{p}: está en series_start.yaml sin catalogar" for p in sorted(set(starts) - projects)
    )
    problems.extend(
        f"{p}: inicio de serie inválido {d!r}"
        for p, d in sorted(starts.items())
        if type(d) is not date
    )
    return starts


def _library(entry: dict, domain_of: dict, vocabulary: set, problems: list[str]) -> Library:
    project = entry["project"]
    if "repo" in entry:
        problems.append(f"{project}: el repo va en repos.yaml")
    category = entry.get("category")
    if category is None:
        problems.append(f"{project}: no tiene categoría")
    elif category not in domain_of:
        problems.append(f"{project}: categoría inexistente {category}")
    tags = tuple(entry.get("tags") or ())
    problems.extend(
        f"{project}: tag fuera del vocabulario {t}" for t in tags if t not in vocabulary
    )
    versioning = entry.get("versioning")
    if versioning not in (None, "calver"):
        problems.append(f"{project}: versioning solo acepta calver, no {versioning!r}")
    return Library(
        project, category, tags, None, entry.get("renamed_from"), calver=versioning == "calver"
    )


def _read_releases(data: dict, problems: list[str]) -> tuple[PythonRelease, ...]:
    releases: dict[str, PythonRelease] = {}
    for entry in data.get("releases", []):
        release = PythonRelease(entry["version"], entry["released"], entry.get("end_of_life"))
        if release.version in releases:
            problems.append(f"release de Python duplicado: {release.version}")
        if release.end_of_life and release.end_of_life < release.released:
            problems.append(f"release {release.version}: termina antes de empezar")
        releases[release.version] = release
    return tuple(sorted(releases.values(), key=lambda r: r.released))


class Catalog:
    def __init__(
        self,
        libraries: dict[str, Library],
        domain_of: dict[str, str],
        *,
        top: Mapping[int, Sequence[str]] | None = None,
        releases: Sequence[PythonRelease] = (),
        labels: Mapping[str, Mapping[str, str]] | None = None,
        domains: Sequence[Domain] = (),
        tags: Sequence[str] = (),
        starts: Mapping[str, date] | None = None,
        highlights: Sequence[PythonHighlight] = (),
        guides: Mapping[str, LibraryGuide] | None = None,
        excluded: frozenset[int] = frozenset(),
    ) -> None:
        self._excluded = excluded
        self._highlights = tuple(highlights)
        self._guides = dict(guides or {})
        self._libraries = libraries
        self._domain_of = domain_of
        self._top = top or {}
        self._releases = tuple(releases)
        self._labels = labels or {}
        self._domains = tuple(domains)
        self._tags = tuple(tags)
        self._starts = dict(starts or {})
        self._renamed_to = {
            lib.renamed_from: lib.project for lib in libraries.values() if lib.renamed_from
        }
        self.projects = tuple(sorted(libraries))

    @classmethod
    def load(cls, root: Path) -> Catalog:
        """Lee `taxonomy.yaml`, `libraries.yaml` y `top100.yaml`; falla con todos los errores."""
        root = Path(root)
        problems: list[str] = []
        taxonomy = _read(root / "taxonomy.yaml", problems) or {}
        entries = _read(root / "libraries.yaml", problems) or []
        top = _read(root / "top100.yaml", problems) or {}
        releases = _read_releases(_read(root / "python_releases.yaml", problems) or {}, problems)
        domain_of, vocabulary, labels, domains = _read_taxonomy(taxonomy, problems)
        libraries: dict[str, Library] = {}
        for entry in entries:
            library = _library(entry, domain_of, set(vocabulary), problems)
            if library.project in libraries:
                problems.append(f"proyecto duplicado: {library.project}")
            libraries[library.project] = library
        problems.extend(
            f"{library.project}: renombre a un paquete fuera del catálogo {library.renamed_from}"
            for library in libraries.values()
            if library.renamed_from and library.renamed_from not in libraries
        )
        ranked = {project for names in top.get("years", {}).values() for project in names}
        problems.extend(
            f"{p}: está en el top 100 sin categorizar" for p in sorted(ranked - set(libraries))
        )
        repos = _read_repos(_read(root / "repos.yaml", problems) or {}, set(libraries), problems)
        starts = _read_starts(root / "series_start.yaml", set(libraries), problems)
        versions = {release.version for release in releases}
        highlights = _read_highlights(root / "python_highlights.yaml", versions, problems)
        guides = _read_guides(root / "library_guides.yaml", set(libraries), problems)
        excluded = _read_excluded(root / "repos_excluded.yaml", problems)
        if problems:
            raise CatalogError(problems)
        libraries = {p: replace(lib, repo=repos[p]) for p, lib in libraries.items()}
        ranking = {int(year): tuple(names) for year, names in top.get("years", {}).items()}
        return cls(
            libraries,
            domain_of,
            top=ranking,
            releases=releases,
            labels=labels,
            domains=domains,
            tags=vocabulary,
            starts=starts,
            highlights=highlights,
            guides=guides,
            excluded=excluded,
        )

    def library(self, project: str) -> Library:
        return self._libraries[project]

    def libraries(self) -> tuple[Library, ...]:
        return tuple(self._libraries[p] for p in self.projects)

    def domains(self) -> tuple[Domain, ...]:
        """Dominios con sus categorías, en el orden de la taxonomía."""
        return self._domains

    def tags(self) -> tuple[str, ...]:
        return self._tags

    def series_start(self, project: str) -> date | None:
        """Primera versión que sigue en PyPI, si el nombre tuvo antes descargas de otra cosa."""
        return self._starts.get(project)

    def renamed_to(self, project: str) -> str | None:
        """El nombre nuevo de un paquete renombrado, si está en el catálogo."""
        return self._renamed_to.get(project)

    def repos(self) -> tuple[str, ...]:
        """Repos de GitHub del catálogo, sin repetir: varios paquetes pueden compartir uno."""
        return tuple(sorted({lib.repo for lib in self._libraries.values() if lib.repo}))

    def projects_of_repo(self, repo: str) -> tuple[str, ...]:
        return tuple(p for p in self.projects if self._libraries[p].repo == repo)

    def domain_of(self, category: str) -> str:
        return self._domain_of[category]

    def top(self, year: int) -> tuple[str, ...]:
        """El top 100 de todo PyPI de ese año, en orden; vacío si no está generado."""
        return tuple(self._top.get(year, ()))

    def python_releases(self) -> tuple[PythonRelease, ...]:
        """Versiones menores de CPython, de la más vieja a la más nueva."""
        return self._releases

    def python_highlights(self) -> tuple[PythonHighlight, ...]:
        """Novedades curadas por versión, en el orden del archivo."""
        return self._highlights

    def guide(self, project: str) -> LibraryGuide | None:
        """La guía curada de la librería, si tiene."""
        return self._guides.get(project)

    def excluded_repos(self) -> frozenset[int]:
        """`repo_id` que Descubrir no muestra (pedidos de retiro o contenido engañoso)."""
        return self._excluded

    def labels(self) -> Mapping[str, Mapping[str, str]]:
        """Etiquetas EN/ES de dominios, categorías y tags, por slug."""
        return self._labels


def refresh_top100(
    root: Path, source: _TopSource, *, now: datetime, frozen: Collection[int]
) -> list[str]:
    """Actualiza `top100.yaml` y devuelve los paquetes del top que no estaban antes.

    Solo los años ya congelados quedan fijos. Un año que cerró pero no se congeló se vuelve a
    pedir: en enero, el ranking guardado del año anterior es el de la última corrida de diciembre
    o anterior, no el del año completo. Un año sin datos en la fuente todavía no entra.
    """
    path = Path(root) / "top100.yaml"
    years: dict[int, list[str]] = (
        yaml.safe_load(path.read_text(encoding="utf-8"))["years"] if path.exists() else {}
    )
    known = {project for names in years.values() for project in names}
    current = now.astimezone(UTC).year
    fixed = set(frozen) & set(years)
    pending = [y for y in range(FIRST_RANKED_YEAR, current + 1) if y not in fixed]
    fetched = source.top_projects(pending, 100)
    years.update({year: list(names) for year, names in fetched.items()})
    text = yaml.safe_dump({"years": dict(sorted(years.items()))}, allow_unicode=True)
    path.write_text(_HEADER + text, encoding="utf-8")
    return sorted({p for names in years.values() for p in names} - known)


def refresh_series_start(
    root: Path, source: _UploadSource, series: Mapping[str, Mapping[date, int]]
) -> dict[str, date]:
    """Escribe `series_start.yaml` y devuelve los inicios de serie que quedaron."""
    starts: dict[str, date] = {}
    for project in sorted(series):
        upload = source.first_upload(project)
        if upload is None:
            continue
        earlier = [n for day, n in series[project].items() if day < upload and n > 0]
        if earlier and sum(earlier) / len(earlier) < TRACE_DAILY:
            starts[project] = upload
    text = yaml.safe_dump({"starts": starts}, allow_unicode=True)
    path = Path(root) / "series_start.yaml"
    path.write_text(_STARTS_HEADER.format(trace=TRACE_DAILY) + text, encoding="utf-8")
    return starts
