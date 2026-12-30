"""Catálogo: YAML de ejemplo → librerías, categorías, validaciones y top 100."""

from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml

from ecopy.catalog import Catalog, CatalogError, refresh_series_start, refresh_top100

TAXONOMY = {
    "domains": [
        {
            "slug": "development",
            "en": "Development",
            "es": "Desarrollo",
            "categories": [
                {"slug": "web", "en": "Web", "es": "Web"},
                {"slug": "testing", "en": "Testing", "es": "Testing"},
            ],
        }
    ],
    "tags": [{"slug": "async", "en": "Async", "es": "Asíncrono"}],
}
LIBRARIES = [
    {"project": "fastapi", "category": "web", "tags": ["async"]},
    {"project": "pytest", "category": "testing"},
]
REPOS = {"repos": {"fastapi": "fastapi/fastapi", "pytest": None}}
TOP = {"years": {2024: ["fastapi"]}}
RELEASES = {
    "releases": [
        {"version": "3.12", "released": date(2023, 10, 2), "end_of_life": date(2028, 10, 31)},
        {"version": "2.5", "released": date(2006, 9, 19)},
    ]
}


def write(root, *, taxonomy=TAXONOMY, libraries=LIBRARIES, top=TOP, releases=RELEASES, repos=REPOS):
    root.mkdir(exist_ok=True)
    (root / "taxonomy.yaml").write_text(yaml.safe_dump(taxonomy, allow_unicode=True))
    (root / "libraries.yaml").write_text(yaml.safe_dump(libraries, allow_unicode=True))
    (root / "top100.yaml").write_text(yaml.safe_dump(top))
    (root / "python_releases.yaml").write_text(yaml.safe_dump(releases))
    if repos is not None:
        (root / "repos.yaml").write_text(yaml.safe_dump(repos))
    return root


def problems(root) -> str:
    with pytest.raises(CatalogError) as error:
        Catalog.load(root)
    return "\n".join(error.value.problems)


def test_loads_libraries_with_their_category_and_domain(tmp_path):
    catalog = Catalog.load(write(tmp_path / "c"))

    assert catalog.projects == ("fastapi", "pytest")
    library = catalog.library("fastapi")
    assert (library.category, library.tags, library.repo) == ("web", ("async",), "fastapi/fastapi")
    assert catalog.domain_of("testing") == "development"


def test_tags_repo_and_rename_are_optional(tmp_path):
    library = Catalog.load(write(tmp_path / "c")).library("pytest")

    assert (library.tags, library.repo, library.renamed_from) == ((), None, None)


def test_a_library_can_be_marked_as_calendar_versioned(tmp_path):
    libraries = [{"project": "fastapi", "category": "web", "versioning": "calver"}, LIBRARIES[1]]
    catalog = Catalog.load(write(tmp_path / "c", libraries=libraries))

    assert catalog.library("fastapi").calver is True
    assert catalog.library("pytest").calver is False


def test_versioning_accepts_only_calver(tmp_path):
    libraries = [{"project": "fastapi", "category": "web", "versioning": "semver"}]

    assert "versioning" in problems(write(tmp_path / "c", libraries=libraries))


def test_an_unknown_category_is_rejected(tmp_path):
    root = write(tmp_path / "c", libraries=[{"project": "fastapi", "category": "nope"}])

    assert "nope" in problems(root)


def test_a_tag_outside_the_vocabulary_is_rejected(tmp_path):
    libraries = [{"project": "fastapi", "category": "web", "tags": ["ml"]}]

    assert "ml" in problems(write(tmp_path / "c", libraries=libraries))


def test_a_duplicated_project_is_rejected(tmp_path):
    libraries = [{"project": "fastapi", "category": "web"}] * 2

    assert "duplicado" in problems(write(tmp_path / "c", libraries=libraries))


def test_a_library_needs_a_category(tmp_path):
    assert "fastapi" in problems(write(tmp_path / "c", libraries=[{"project": "fastapi"}]))


def test_a_rename_must_point_to_a_project_of_the_catalog(tmp_path):
    libraries = [{"project": "fastapi", "category": "web", "renamed_from": "starlite"}]

    assert "starlite" in problems(write(tmp_path / "c", libraries=libraries))


def test_a_valid_rename_is_a_link_between_two_libraries(tmp_path):
    libraries = [
        {"project": "pypdf", "category": "web", "renamed_from": "pypdf2"},
        {"project": "pypdf2", "category": "web"},
    ]
    repos = {"repos": {"pypdf": None, "pypdf2": None}}
    catalog = Catalog.load(
        write(tmp_path / "c", libraries=libraries, top={"years": {}}, repos=repos)
    )

    assert catalog.library("pypdf").renamed_from == "pypdf2"


def test_every_top_project_must_be_categorized(tmp_path):
    root = write(tmp_path / "c", top={"years": {2024: ["urllib3"]}})

    assert "urllib3" in problems(root)


def test_all_problems_are_reported_together(tmp_path):
    libraries = [
        {"project": "a", "category": "nope"},
        {"project": "b", "category": "web", "tags": ["ml"]},
    ]

    text = problems(write(tmp_path / "c", libraries=libraries, top={"years": {}}))

    assert "nope" in text and "ml" in text


def test_a_duplicated_slug_in_the_taxonomy_is_rejected(tmp_path):
    taxonomy = {
        "domains": [
            {
                "slug": "d",
                "en": "D",
                "es": "D",
                "categories": [
                    {"slug": "web", "en": "A", "es": "A"},
                    {"slug": "web", "en": "B", "es": "B"},
                ],
            }
        ],
        "tags": [],
    }

    assert "web" in problems(
        write(tmp_path / "c", taxonomy=taxonomy, libraries=[], top={"years": {}})
    )


def test_a_label_is_required_in_both_languages(tmp_path):
    taxonomy = {"domains": [{"slug": "d", "en": "D", "categories": []}], "tags": []}

    assert "es" in problems(
        write(tmp_path / "c", taxonomy=taxonomy, libraries=[], top={"years": {}})
    )


def test_a_missing_file_is_reported(tmp_path):
    root = write(tmp_path / "c")
    (root / "top100.yaml").unlink()

    assert "top100.yaml" in problems(root)


def test_top_gives_the_ranking_of_a_year(tmp_path):
    catalog = Catalog.load(write(tmp_path / "c"))

    assert catalog.top(2024) == ("fastapi",)
    assert catalog.top(2030) == ()


def test_python_releases_are_read_in_order_with_optional_end_of_life(tmp_path):
    releases = Catalog.load(write(tmp_path / "c")).python_releases()

    assert [(r.version, r.released, r.end_of_life) for r in releases] == [
        ("2.5", date(2006, 9, 19), None),
        ("3.12", date(2023, 10, 2), date(2028, 10, 31)),
    ]


def test_a_duplicated_python_release_is_rejected(tmp_path):
    entry = {"version": "3.12", "released": date(2023, 10, 2)}

    root = write(tmp_path / "c", releases={"releases": [entry, entry]})

    assert "3.12" in problems(root)


def test_a_python_release_ending_before_it_starts_is_rejected(tmp_path):
    entry = {"version": "3.0", "released": date(2020, 1, 2), "end_of_life": date(2020, 1, 1)}

    assert "3.0" in problems(write(tmp_path / "c", releases={"releases": [entry]}))


def test_labels_are_available_by_slug_for_domains_and_categories(tmp_path):
    labels = Catalog.load(write(tmp_path / "c")).labels()

    assert labels["web"] == {"en": "Web", "es": "Web"}
    assert labels["development"] == {"en": "Development", "es": "Desarrollo"}


class FakeTop:
    def __init__(self) -> None:
        self.asked: list[list[int]] = []

    def top_projects(self, years, n=100):
        self.asked.append(list(years))
        return {year: (f"new{year}", "fastapi") for year in years}


NOW = datetime(2026, 11, 9, tzinfo=UTC)


def test_refresh_keeps_closed_years_and_rereads_the_current_one(tmp_path):
    root = tmp_path / "c"
    root.mkdir()
    closed = {year: ["old"] for year in range(2017, 2026)}
    (root / "top100.yaml").write_text(yaml.safe_dump({"years": {**closed, 2026: ["stale"]}}))
    source = FakeTop()

    added = refresh_top100(root, source, now=NOW, frozen=range(2017, 2026))

    assert source.asked == [[2026]]
    saved = yaml.safe_load((root / "top100.yaml").read_text())["years"]
    assert saved[2017] == ["old"]
    assert saved[2026] == ["new2026", "fastapi"]
    assert added == ["fastapi", "new2026"]


def test_first_refresh_reads_every_year_since_2017(tmp_path):
    root = tmp_path / "c"
    root.mkdir()
    source = FakeTop()

    refresh_top100(root, source, now=NOW, frozen=())

    assert source.asked == [list(range(2017, 2027))]


def test_in_january_the_year_that_closed_is_read_again_until_it_is_frozen(tmp_path):
    root = tmp_path / "c"
    root.mkdir()
    saved = {year: ["old"] for year in range(2017, 2027)}
    (root / "top100.yaml").write_text(yaml.safe_dump({"years": saved}))
    source = FakeTop()

    refresh_top100(root, source, now=datetime(2027, 1, 3, tzinfo=UTC), frozen=range(2017, 2026))

    assert source.asked == [[2026, 2027]]
    years = yaml.safe_load((root / "top100.yaml").read_text())["years"]
    assert years[2026] == ["new2026", "fastapi"] and years[2025] == ["old"]


def test_a_year_the_source_has_no_data_for_yet_is_left_out(tmp_path):
    root = tmp_path / "c"
    root.mkdir()
    (root / "top100.yaml").write_text(yaml.safe_dump({"years": {2017: ["old"]}}))

    class NothingIn2027(FakeTop):
        def top_projects(self, years, n=100):
            return {y: names for y, names in super().top_projects(years, n).items() if y != 2027}

    refresh_top100(root, NothingIn2027(), now=datetime(2027, 1, 1, tzinfo=UTC), frozen=[2017])

    years = yaml.safe_load((root / "top100.yaml").read_text())["years"]
    assert 2027 not in years and years[2026] == ["new2026", "fastapi"]


def test_a_library_without_an_entry_in_repos_is_rejected(tmp_path):
    root = write(tmp_path / "c", repos={"repos": {"fastapi": "fastapi/fastapi"}})

    assert "pytest" in problems(root)


def test_a_catalog_without_a_repos_file_is_rejected(tmp_path):
    assert "repos.yaml" in problems(write(tmp_path / "c", repos=None))


@pytest.mark.parametrize("bad", ["fastapi", "a/b/c", "../etc", "a/..", "a/b c", "a/b?x=1"])
def test_a_repo_that_is_not_owner_and_name_is_rejected(tmp_path, bad):
    root = write(tmp_path / "c", repos={"repos": {"fastapi": bad, "pytest": None}})

    assert "fastapi" in problems(root)


def test_a_repo_for_a_package_outside_the_catalog_is_rejected(tmp_path):
    repos = {"repos": {"fastapi": "a/b", "pytest": None, "ghost": "c/d"}}

    assert "ghost" in problems(write(tmp_path / "c", repos=repos))


def test_repo_in_the_libraries_file_is_rejected(tmp_path):
    libraries = [{"project": "fastapi", "category": "web", "repo": "a/b"}, LIBRARIES[1]]

    assert "repos.yaml" in problems(write(tmp_path / "c", libraries=libraries))


def test_the_taxonomy_and_the_tags_are_listed_in_order(tmp_path):
    catalog = Catalog.load(write(tmp_path / "c"))

    assert [(d.slug, d.categories) for d in catalog.domains()] == [
        ("development", ("web", "testing"))
    ]
    assert catalog.tags() == ("async",)
    assert catalog.labels()["async"] == {"en": "Async", "es": "Asíncrono"}
    assert [lib.project for lib in catalog.libraries()] == ["fastapi", "pytest"]


def test_a_rename_is_followed_in_both_directions(tmp_path):
    libraries = [
        {"project": "fastapi", "category": "web", "renamed_from": "pytest"},
        LIBRARIES[1],
    ]

    catalog = Catalog.load(write(tmp_path / "c", libraries=libraries))

    assert catalog.renamed_to("pytest") == "fastapi"
    assert catalog.renamed_to("fastapi") is None


def test_repos_are_unique_and_know_the_packages_that_share_them(tmp_path):
    libraries = [*LIBRARIES, {"project": "fastapi-cli", "category": "web"}]
    repos = {"repos": {"fastapi": "a/b", "fastapi-cli": "a/b", "pytest": None}}

    catalog = Catalog.load(write(tmp_path / "c", libraries=libraries, repos=repos))

    assert catalog.repos() == ("a/b",)
    assert catalog.projects_of_repo("a/b") == ("fastapi", "fastapi-cli")


def test_series_starts_are_optional_and_read_by_project(tmp_path):
    root = write(tmp_path / "c")
    assert Catalog.load(root).series_start("fastapi") is None

    (root / "series_start.yaml").write_text("starts:\n  fastapi: 2020-02-18\n")

    catalog = Catalog.load(root)
    assert catalog.series_start("fastapi") == date(2020, 2, 18)
    assert catalog.series_start("pytest") is None


def test_a_series_start_must_be_a_date_of_a_cataloged_project(tmp_path):
    root = write(tmp_path / "c")
    (root / "series_start.yaml").write_text("starts:\n  fastapi: soon\n  ghost: 2020-02-18\n")

    found = problems(root)

    assert "fastapi: inicio de serie inválido" in found
    assert "ghost: está en series_start.yaml sin catalogar" in found


class FakeUploads:
    def __init__(self, uploads):
        self.uploads = uploads

    def first_upload(self, project):
        return self.uploads.get(project)


def days(start: date, count: int, downloads: int) -> dict[date, int]:
    return {date.fromordinal(start.toordinal() + i): downloads for i in range(count)}


def test_a_name_with_trace_downloads_before_its_first_upload_gets_a_series_start(tmp_path):
    root = write(tmp_path / "c")
    series = {
        # Nombre reusado: antes de la primera subida vigente hubo un goteo de otra cosa.
        "fastapi": {**days(date(2018, 2, 26), 10, 99), date(2020, 2, 18): 5000},
        # Mismo proyecto con versiones viejas borradas: el volumen previo es historia real.
        "pytest": {**days(date(2018, 2, 26), 10, 100), date(2020, 2, 18): 5000},
    }
    source = FakeUploads({"fastapi": date(2020, 2, 18), "pytest": date(2020, 2, 18)})

    changed = refresh_series_start(root, source, series)

    assert changed == {"fastapi": date(2020, 2, 18)}
    assert Catalog.load(root).series_start("fastapi") == date(2020, 2, 18)
    assert Catalog.load(root).series_start("pytest") is None


def test_no_start_without_earlier_downloads_or_without_a_known_upload(tmp_path):
    root = write(tmp_path / "c")
    series = {"fastapi": {date(2020, 2, 18): 7}, "pytest": {date(2019, 1, 1): 7}}
    source = FakeUploads({"fastapi": date(2020, 2, 18)})

    assert refresh_series_start(root, source, series) == {}
    assert "starts: {}" in (root / "series_start.yaml").read_text()


def highlight(**changes) -> dict:
    entry = {
        "version": "3.12",
        "source": {"pep": 695},
        "title": {"en": "Type parameter syntax", "es": "Sintaxis de parámetros de tipo"},
        "summary": {
            "en": "Generic classes without TypeVar.",
            "es": "Clases genéricas sin TypeVar.",
        },
    }
    return {**entry, **changes}


def with_highlights(root, *entries):
    write(root)
    (root / "python_highlights.yaml").write_text(
        yaml.safe_dump({"highlights": list(entries)}, allow_unicode=True)
    )
    return root


def test_without_highlights_file_there_are_no_highlights(tmp_path):
    assert Catalog.load(write(tmp_path / "c")).python_highlights() == ()


def test_highlights_keep_their_order_texts_and_source_link(tmp_path):
    whatsnew = highlight(source={"whatsnew": "improved-error-messages"})
    catalog = Catalog.load(with_highlights(tmp_path / "c", highlight(), whatsnew))

    first, second = catalog.python_highlights()
    assert (first.version, first.pep, first.title["es"]) == (
        "3.12",
        695,
        "Sintaxis de parámetros de tipo",
    )
    assert first.url == "https://peps.python.org/pep-0695/"
    assert second.url == "https://docs.python.org/3/whatsnew/3.12.html#improved-error-messages"


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (highlight(version="3.99"), "3.99"),
        (highlight(source={}), "fuente"),
        (highlight(source={"pep": 695, "whatsnew": "x"}), "fuente"),
        (highlight(source={"pep": "695"}), "fuente"),
        (highlight(source={"whatsnew": "Bad#anchor"}), "fuente"),
        (highlight(title={"en": "Only English"}), "es"),
        (highlight(summary={"en": "Use `match`", "es": "Usá match"}), "texto plano"),
        (highlight(title={"en": "<b>x</b>", "es": "x"}), "texto plano"),
        (highlight(summary={"en": "x" * 241, "es": "x"}), "largo"),
    ],
)
def test_an_invalid_highlight_is_rejected(tmp_path, entry, expected):
    assert expected in problems(with_highlights(tmp_path / "c", entry))


def guide(**changes) -> dict:
    entry = {
        "project": "fastapi",
        "use": {"en": "Build HTTP APIs.", "es": "Construir APIs HTTP."},
        "solves": {"en": "Validation by hand.", "es": "Validar a mano."},
        "why": {"en": "Type hints become docs.", "es": "Los tipos se vuelven documentación."},
        "example": "from fastapi import FastAPI\n\napp = FastAPI()\n",
        "docs": "https://fastapi.tiangolo.com/",
    }
    return {**entry, **changes}


def with_guides(root, *entries):
    write(root)
    (root / "library_guides.yaml").write_text(
        yaml.safe_dump({"guides": list(entries)}, allow_unicode=True)
    )
    return root


def test_without_guides_file_no_library_has_a_guide(tmp_path):
    assert Catalog.load(write(tmp_path / "c")).guide("fastapi") is None


def test_a_guide_is_read_by_project_with_its_texts_example_and_docs(tmp_path):
    catalog = Catalog.load(with_guides(tmp_path / "c", guide()))

    found = catalog.guide("fastapi")
    assert found.use == {"en": "Build HTTP APIs.", "es": "Construir APIs HTTP."}
    assert found.solves["es"] == "Validar a mano."
    assert found.why["en"] == "Type hints become docs."
    assert found.example == "from fastapi import FastAPI\n\napp = FastAPI()"
    assert found.docs == "https://fastapi.tiangolo.com/"
    assert catalog.guide("pytest") is None


def test_docs_link_is_optional(tmp_path):
    entry = guide()
    del entry["docs"]
    assert Catalog.load(with_guides(tmp_path / "c", entry)).guide("fastapi").docs is None


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (guide(project="flask"), "fuera del catálogo"),
        (guide(use={"en": "Only English"}), "use en es"),
        (guide(solves={"en": "Use `x`", "es": "x"}), "texto plano"),
        (guide(why={"en": "x" * 241, "es": "x"}), "largo"),
        (guide(example=""), "ejemplo"),
        (guide(example="def broken(:\n"), "no es Python válido"),
        (guide(example="x = 1\n" * 21), "más de 20 líneas"),
        (guide(example="x = '" + "a" * 74 + "'\n"), "más de 79"),
        (guide(example="if x:\n\ty = 1\n"), "tabulaciones"),
        (guide(docs="http://fastapi.tiangolo.com/"), "https"),
        (guide(docs='https://x.org/"><script>'), "https"),
    ],
)
def test_an_invalid_guide_is_rejected(tmp_path, entry, expected):
    assert expected in problems(with_guides(tmp_path / "c", entry))


def test_a_project_with_two_guides_is_rejected(tmp_path):
    assert "guía duplicada" in problems(with_guides(tmp_path / "c", guide(), guide()))


def test_the_real_guides_are_valid_and_cover_the_best_known_libraries():
    """Datos reales: `catalog/library_guides.yaml` pasa todas las reglas de `Catalog.load`."""
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    for project in ("requests", "numpy", "pandas", "django", "fastapi", "pytest"):
        assert catalog.guide(project) is not None, project


# Guías del PR #17 (2026-12-01): las primeras 31, de las librerías más conocidas.
ORIGINAL_GUIDES = [
    "requests",
    "httpx",
    "aiohttp",
    "fastapi",
    "django",
    "flask",
    "uvicorn",
    "pydantic",
    "attrs",
    "sqlalchemy",
    "alembic",
    "numpy",
    "pandas",
    "polars",
    "pyarrow",
    "matplotlib",
    "scikit-learn",
    "torch",
    "pytest",
    "mypy",
    "click",
    "typer",
    "rich",
    "tqdm",
    "jinja2",
    "pyyaml",
    "beautifulsoup4",
    "pillow",
    "boto3",
    "celery",
    "python-dateutil",
]


def test_the_original_guides_are_there():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in ORIGINAL_GUIDES if catalog.guide(p) is None] == []
    assert len(set(ORIGINAL_GUIDES)) == 31


# Tanda 1 de guías (2026-12-02): librerías de uso directo, una o dos por categoría.
FIRST_BATCH = [
    "cryptography",
    "pyjwt",
    "python-dotenv",
    "starlette",
    "websockets",
    "jsonschema",
    "pydantic-settings",
    "lxml",
    "orjson",
    "pygments",
    "markdown",
    "scipy",
    "tenacity",
    "opentelemetry-sdk",
    "psutil",
    "coverage",
    "openai",
    "huggingface-hub",
    "openpyxl",
    "networkx",
    "redis",
    "psycopg",
    "textual",
    "tabulate",
    "joblib",
    "sympy",
    "rapidfuzz",
    "ipython",
    "plotly",
    "seaborn",
]


def test_the_first_batch_of_guides_is_there():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in FIRST_BATCH if catalog.guide(p) is None] == []


# Ronda 2 (2026-12-02): la primera librería sin guía de cada una de las 40 categorías.
SECOND_ROUND = [
    "packaging",
    "setuptools",
    "botocore",
    "pluggy",
    "pydantic-core",
    "anyio",
    "grpcio-status",
    "markupsafe",
    "opentelemetry-api",
    "colorama",
    "soupsieve",
    "litellm",
    "oauthlib",
    "psycopg2-binary",
    "docutils",
    "threadpoolctl",
    "kiwisolver",
    "snowflake-connector-python",
    "mpmath",
    "aiofiles",
    "babel",
    "narwhals",
    "pypdf",
    "databricks-sdk",
    "pyzmq",
    "shapely",
    "faker",
    "numba",
    "nltk",
    "opencv-python",
    "statsmodels",
    "omegaconf",
    "mlflow",
    "av",
    "streamlit",
    "yfinance",
    "pyserial",
    "prophet",
    "pyqt6",
    "pygame",
]


def test_the_second_round_gives_every_category_a_guide():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in SECOND_ROUND if catalog.guide(p) is None] == []
    assert len(SECOND_ROUND) == 40


# Ronda 3 (2026-12-09): la siguiente sin guía de cada categoría por descargas de 2026.
THIRD_ROUND = [
    "soundfile",
    "py4j",
    "prompt-toolkit",
    "aiobotocore",
    "hydra-core",
    "gradio",
    "awswrangler",
    "nbformat",
    "sqlparse",
    "pyside6",
    "pip",
    "uvloop",
    "mistune",
    "xlsxwriter",
    "urllib3",
    "pybullet",
    "pyproj",
    "googleapis-common-protos",
    "text-unidecode",
    "imageio",
    "mcp",
    "safetensors",
    "confluent-kafka",
    "wandb",
    "sentencepiece",
    "opentelemetry-semantic-conventions",
    "ortools",
    "python-slugify",
    "quantlib",
    "pymodbus",
    "biopython",
    "selenium",
    "rsa",
    "protobuf",
    "pymc",
    "factory-boy",
    "iniconfig",
    "statsforecast",
    "contourpy",
    "python-multipart",
]


def test_the_third_round_adds_one_guide_per_category():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in THIRD_ROUND if catalog.guide(p) is None] == []
    assert len(set(THIRD_ROUND)) == 40
    assert set(THIRD_ROUND).isdisjoint(ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND)
    categories = {catalog.library(p).category for p in THIRD_ROUND}
    assert len(categories) == 40


# Ronda 4 (2026-12-11): la siguiente sin guía de cada categoría por descargas de 2026. imaging
# ya tenía guía en sus 3 librerías, así que son 39 categorías; la 40 es la siguiente sin guía de
# todo el catálogo (typing-extensions).
FOURTH_ROUND = [
    "pydub",
    "databricks-sql-connector",
    "termcolor",
    "s3transfer",
    "configparser",
    "dash",
    "dbt-core",
    "ipykernel",
    "asyncpg",
    "pyqt5",
    "wheel",
    "dill",
    "sphinx",
    "pymupdf",
    "certifi",
    "panda3d",
    "geopandas",
    "google-api-core",
    "pycountry",
    "langchain",
    "xgboost",
    "kombu",
    "sagemaker",
    "spacy",
    "prometheus-client",
    "pulp",
    "arrow",
    "vectorbt",
    "gpiozero",
    "rdkit",
    "html5lib",
    "pyopenssl",
    "msgpack",
    "pingouin",
    "mimesis",
    "pytest-asyncio",
    "sktime",
    "cycler",
    "werkzeug",
    "typing-extensions",
]


def test_the_fourth_round_adds_the_next_guide_of_every_category_with_libraries_left():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in FOURTH_ROUND if catalog.guide(p) is None] == []
    assert len(set(FOURTH_ROUND)) == 40
    assert set(FOURTH_ROUND).isdisjoint(ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND + THIRD_ROUND)
    categories = {catalog.library(p).category for p in FOURTH_ROUND}
    assert len(categories) == 39
    assert "imaging" not in categories


FIFTH_ROUND = [
    "yt-dlp",
    "pyspark",
    "argcomplete",
    "s3fs",
    "dynaconf",
    "panel",
    "delta-spark",
    "pandas-stubs",
    "pymongo",
    "flet",
    "virtualenv",
    "cloudpickle",
    "readme-renderer",
    "python-docx",
    "idna",
    "arcade",
    "geopy",
    "grpcio",
    "python-i18n",
    "google-genai",
    "torchvision",
    "amqp",
    "optuna",
    "gensim",
    "opentelemetry-exporter-otlp",
    "cvxpy",
    "pendulum",
    "backtrader",
    "astropy",
    "scrapy",
    "defusedxml",
    "email-validator",
    "pytest-cov",
    "darts",
    "altair",
    "itsdangerous",
    "charset-normalizer",
    "cffi",
    "six",
    "pycparser",
]


def test_the_fifth_round_adds_the_next_guide_of_every_category_with_libraries_left():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in FIFTH_ROUND if catalog.guide(p) is None] == []
    assert len(set(FIFTH_ROUND)) == 40
    earlier = ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND + THIRD_ROUND + FOURTH_ROUND
    assert set(FIFTH_ROUND).isdisjoint(earlier)
    categories = {catalog.library(p).category for p in FIFTH_ROUND}
    assert len(categories) == 36
    assert categories.isdisjoint({"imaging", "robotics-iot", "statistics", "synthetic-data"})


SIXTH_ROUND = [
    "librosa",
    "ray",
    "google-auth",
    "reflex",
    "dask",
    "nbconvert",
    "pymysql",
    "kivy",
    "hatchling",
    "multiprocess",
    "mkdocs",
    "xlrd",
    "rasterio",
    "requests-oauthlib",
    "tokenizers",
    "tensorboard",
    "pika",
    "dvc",
    "sentry-sdk",
    "absl-py",
    "cupy",
    "pynacl",
    "pytest-xdist",
    "graphviz",
    "h11",
    "annotated-types",
    "typing-inspection",
    "fsspec",
    "httpcore",
    "platformdirs",
    "filelock",
    "pathspec",
    "jmespath",
    "rpds-py",
    "markdown-it-py",
    "yarl",
    "multidict",
    "tzdata",
    "referencing",
    "propcache",
]


def test_the_sixth_round_fills_categories_up_to_ten_and_the_rest_from_the_whole_catalog():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in SIXTH_ROUND if catalog.guide(p) is None] == []
    assert len(set(SIXTH_ROUND)) == 40
    earlier = ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND + THIRD_ROUND + FOURTH_ROUND
    assert set(SIXTH_ROUND).isdisjoint(earlier + FIFTH_ROUND)
    per_category = Counter(catalog.library(p).category for p in SIXTH_ROUND)
    assert len(per_category) == 25
    assert per_category["foundations"] == 16
    assert set(per_category).isdisjoint({"cli", "serialization", "web"})


SEVENTH_ROUND = [
    "moviepy",
    "awscli",
    "great-expectations",
    "opensearch-py",
    "ruff",
    "backoff",
    "mkdocs-material",
    "reportlab",
    "folium",
    "requests-toolbelt",
    "tiktoken",
    "lightgbm",
    "feast",
    "python-json-logger",
    "h5py",
    "keyring",
    "pytest-mock",
    "bokeh",
    "pyasn1",
    "pytz",
    "mdurl",
    "jsonschema-specifications",
    "importlib-metadata",
    "frozenlist",
    "zipp",
    "aiosignal",
    "aiohappyeyeballs",
    "annotated-doc",
    "wrapt",
    "trove-classifiers",
    "sniffio",
    "greenlet",
    "tomlkit",
    "pyasn1-modules",
    "pyparsing",
    "regex",
    "tomli",
    "et-xmlfile",
    "cachetools",
    "more-itertools",
]


def test_the_seventh_round_fills_categories_up_to_ten_and_the_rest_from_the_whole_catalog():
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in SEVENTH_ROUND if catalog.guide(p) is None] == []
    assert len(set(SEVENTH_ROUND)) == 40
    earlier = ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND + THIRD_ROUND + FOURTH_ROUND
    assert set(SEVENTH_ROUND).isdisjoint(earlier + FIFTH_ROUND + SIXTH_ROUND)
    per_category = Counter(catalog.library(p).category for p in SEVENTH_ROUND)
    assert len(per_category) == 19
    assert per_category["foundations"] == 22
    assert set(per_category).isdisjoint({"cli", "data-science", "serialization", "web"})


EIGHTH_ROUND = [
    "mypy-extensions",
    "grpcio-tools",
    "google-cloud-storage",
    "bcrypt",
    "anthropic",
    "nest-asyncio",
    "structlog",
    "datasets",
    "playwright",
    "pytest-timeout",
    "sqlglot",
    "deepdiff",
    "pypdfium2",
    "dateparser",
    "scikit-image",
    "kafka-python",
    "ftfy",
    "h3",
    "faster-whisper",
    "pdoc",
    "exceptiongroup",
    "distlib",
    "wcwidth",
    "sortedcontainers",
    "websocket-client",
    "isodate",
    "gitpython",
    "decorator",
    "azure-core",
    "google-cloud-core",
    "ptyprocess",
    "chardet",
    "pexpect",
    "deprecated",
    "async-timeout",
    "asn1crypto",
    "toml",
    "uritemplate",
    "langchain-core",
    "webencodings",
]


NINTH_ROUND = [
    "openai-whisper",
    "duckdb",
    "trio",
    "python-pptx",
    "phonenumbers",
    "qrcode",
    "langdetect",
    "loguru",
    "humanize",
    "tldextract",
    "responses",
    "importlib-resources",
    "bleach",
    "toolz",
    "future",
    "py",
    "zope-interface",
    "pdfminer-six",
    "apscheduler",
    "appdirs",
    "pyrsistent",
    "entrypoints",
    "diskcache",
    "pyiceberg",
    "unidecode",
    "holidays",
    "pbr",
    "deltalake",
    "argparse",
    "trafilatura",
    "enum34",
    "ipaddress",
    "typing",
    "atomicwrites",
    "funcsigs",
    "futures",
    "singledispatch",
    "backports-ssl-match-hostname",
    "backports-abc",
    "functools32",
]


def test_the_eighth_round_fills_categories_up_to_ten_and_never_past_it():
    """Una por categoría por debajo de 10 (20, con las 77 librerías nuevas del catálogo) y 20
    vacantes con las siguientes de todo el catálogo; ninguna de sus categorías pasa de 10 salvo
    foundations (web ya tenía 12 de rondas anteriores)."""
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in EIGHTH_ROUND if catalog.guide(p) is None] == []
    assert len(set(EIGHTH_ROUND)) == 40
    earlier = ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND + THIRD_ROUND + FOURTH_ROUND
    assert set(EIGHTH_ROUND).isdisjoint(earlier + FIFTH_ROUND + SIXTH_ROUND + SEVENTH_ROUND)
    per_category = Counter(catalog.library(p).category for p in EIGHTH_ROUND)
    assert len(per_category) == 21
    assert per_category["foundations"] == 13
    guided = Counter(catalog.library(p).category for p in catalog.projects if catalog.guide(p))
    assert [c for c in per_category if guided[c] > 10 and c != "foundations"] == []


def test_the_ninth_round_fills_every_category_up_to_ten_or_until_it_runs_out():
    """Una por cada categoría que seguía por debajo de 10 (11) y 29 vacantes con las siguientes de
    todo el catálogo, sin pasar de 10 salvo foundations. Después de esta ronda, toda categoría por
    debajo de 10 ya tiene guía en todas sus librerías."""
    catalog = Catalog.load(Path(__file__).resolve().parent.parent / "catalog")

    assert [p for p in NINTH_ROUND if catalog.guide(p) is None] == []
    assert len(set(NINTH_ROUND)) == 40
    earlier = ORIGINAL_GUIDES + FIRST_BATCH + SECOND_ROUND + THIRD_ROUND + FOURTH_ROUND
    later = FIFTH_ROUND + SIXTH_ROUND + SEVENTH_ROUND + EIGHTH_ROUND
    assert set(NINTH_ROUND).isdisjoint(earlier + later)
    per_category = Counter(catalog.library(p).category for p in NINTH_ROUND)
    assert len(per_category) == 12
    assert per_category["foundations"] == 21
    guided = Counter(catalog.library(p).category for p in catalog.projects if catalog.guide(p))
    assert [c for c in per_category if guided[c] > 10 and c != "foundations"] == []
    short = {c for c, n in guided.items() if n < 10}
    assert [
        p for p in catalog.projects if catalog.library(p).category in short and not catalog.guide(p)
    ] == []


# --- Repos excluidos de Descubrir (8b) ---


def with_excluded(root, text: str):
    (root / "repos_excluded.yaml").write_text(text)
    return root


def test_without_an_exclusion_file_nothing_is_excluded(tmp_path):
    assert Catalog.load(write(tmp_path / "c")).excluded_repos() == frozenset()


def test_excluded_repos_are_read_by_id(tmp_path):
    root = with_excluded(
        write(tmp_path / "c"),
        "excluded:\n"
        "  - repo_id: 123  # someone/thing\n"
        "    reason: pedido de retiro (issue 4)\n"
        "  - repo_id: 456\n"
        "    reason: contenido engañoso\n",
    )

    assert Catalog.load(root).excluded_repos() == frozenset({123, 456})


def test_an_empty_exclusion_list_is_valid(tmp_path):
    root = with_excluded(write(tmp_path / "c"), "excluded: []\n")

    assert Catalog.load(root).excluded_repos() == frozenset()


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ("  - repo_id: '123'\n    reason: x\n", "repo_id"),
        ("  - repo_id: true\n    reason: x\n", "repo_id"),
        ("  - repo_id: 0\n    reason: x\n", "repo_id"),
        ("  - repo_id: 123\n", "reason"),
        ("  - repo_id: 123\n    reason: '  '\n", "reason"),
        ("  - repo_id: 1\n    reason: a\n  - repo_id: 1\n    reason: b\n", "repetido"),
        ("  - repo_id: 1\n    reason: a\n    full_name: a/b\n", "clave"),
    ],
)
def test_an_invalid_exclusion_is_rejected(tmp_path, entry, message):
    root = with_excluded(write(tmp_path / "c"), "excluded:\n" + entry)

    assert message in problems(root)


def test_the_real_exclusion_file_loads():
    root = Path(__file__).resolve().parent.parent / "catalog"

    assert isinstance(Catalog.load(root).excluded_repos(), frozenset)
    assert (root / "repos_excluded.yaml").exists()
