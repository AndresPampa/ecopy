"""Páginas de navegación: catálogo, dominios, categorías, comparador, releases y ficha ampliada."""

import json
import re
from datetime import date
from html.parser import HTMLParser

import pytest

from ecopy.models import (
    BrowseView,
    CategoryPage,
    CategoryShare,
    Coverage,
    DevelopmentVersion,
    DomainPage,
    DomainShare,
    GuideView,
    HighlightItem,
    LibraryRow,
    LibraryView,
    MonthPoint,
    Mover,
    PepItem,
    PythonVersionInfo,
    PythonView,
    ReleaseRow,
    ReleasesView,
    StarPoint,
    StarsView,
    VolumeView,
    YearShare,
    YearView,
)
from ecopy.site import render_site, svg
from ecopy.site.code import KINDS
from ecopy.site.render import STATIC

FULL = Coverage(expected=31, gap=0, degraded=0)
EXTERNAL = 'rel="noopener noreferrer" target="_blank" aria-describedby="new-tab"'
LABELS = {
    "development": {"en": "Development", "es": "Desarrollo"},
    "web": {"en": "Web development", "es": "Desarrollo web"},
    "async": {"en": "Async", "es": "Asíncrono"},
}


def row(project="fastapi", downloads=1_000, **changes) -> LibraryRow:
    base = {
        "project": project,
        "category": "web",
        "domain": "development",
        "tags": ("async",),
        "month": date(2024, 3, 1),
        "downloads": downloads,
        "trend": (0.1, 0.2, 0.3),
    }
    return LibraryRow(**{**base, **changes})


def browse(*rows) -> BrowseView:
    rows = rows or (row(),)
    shares = (
        YearShare(year=2023, status="closed", share=0.5),
        YearShare(year=2024, status="ytd", share=0.75),
    )
    category = CategoryPage(slug="web", domain="development", shares=shares, rows=rows)
    domain = DomainPage(slug="development", shares=shares, categories=(category,))
    releases = ReleasesView(
        as_of=date(2026, 11, 8),
        releases=(
            ReleaseRow(
                version="3.13",
                released=date(2024, 10, 7),
                end_of_life=date(2029, 10, 31),
                status="supported",
            ),
            ReleaseRow(
                version="3.8",
                released=date(2019, 10, 14),
                end_of_life=date(2024, 10, 7),
                status="end_of_life",
            ),
            ReleaseRow(
                version="2.5", released=date(2006, 9, 19), end_of_life=None, status="unknown"
            ),
        ),
    )
    return BrowseView(
        rows=rows, domains=(domain,), releases=releases, tags=("async",), python=python_view()
    )


def pep_item(number=703, title="Making the GIL optional", status="Final") -> PepItem:
    return PepItem(
        number=number, title=title, status=status, url=f"https://peps.python.org/pep-{number:04d}/"
    )


def python_view(**changes) -> PythonView:
    highlight = HighlightItem(
        title={"en": "Free-threaded build", "es": "Compilación sin GIL"},
        summary={"en": "Threads use several cores.", "es": "Los hilos usan varios núcleos."},
        source="PEP 703",
        url="https://peps.python.org/pep-0703/",
    )
    options = {
        "versions": (
            PythonVersionInfo(
                version="3.13",
                released=date(2024, 10, 7),
                end_of_life=date(2029, 10, 31),
                phase="security",
                latest="3.13.9",
                latest_url="https://www.python.org/downloads/release/python-3139/",
                highlights=(highlight,),
                peps=(pep_item(), pep_item(744, "<script>alert(1)</script> JIT")),
            ),
            PythonVersionInfo(
                version="3.8",
                released=date(2019, 10, 14),
                end_of_life=date(2024, 10, 7),
                phase="end_of_life",
            ),
            PythonVersionInfo(
                version="2.5", released=date(2006, 9, 19), end_of_life=None, phase="unknown"
            ),
        ),
        "development": DevelopmentVersion(
            version="3.14", peps=(pep_item(750, "Template strings", "Accepted"),), drafts=4
        ),
        "consulted": {"peps": date(2026, 11, 30)},
        **changes,
    }
    return PythonView(**options)


def view(project="fastapi", **changes) -> LibraryView:
    months = (
        MonthPoint(
            month=date(2024, 2, 1), downloads=40, status="complete", coverage=FULL, share=0.04
        ),
        MonthPoint(month=date(2024, 3, 1), downloads=None, status="complete", coverage=FULL),
        MonthPoint(
            month=date(2024, 4, 1), downloads=5, status="in_progress", coverage=FULL, share=0.01
        ),
    )
    base = {
        "project": project,
        "first_date": date(2024, 2, 1),
        "last_closed_month": months[0],
        "monthly": months,
        "yearly": (),
        "category": "web",
        "domain": "development",
        "tags": ("async",),
        "repo": "fastapi/fastapi",
    }
    return LibraryView(**{**base, **changes})


def year(number=2024) -> YearView:
    mover = Mover(
        project="fastapi", category="web", share=0.2, share_change=1.25, rank=3, rank_change=2
    )
    return YearView(
        year=number,
        status="closed",
        methodology_version=1,
        period_start=date(number, 1, 1),
        period_end=date(number, 12, 31),
        previous_start=None,
        previous_end=None,
        coverage=Coverage(expected=366, gap=0, degraded=0),
        volume=VolumeView(total=9, previous=None, growth=None, discontinuities=()),
        catalog_share=0.5,
        domains=(
            DomainShare(
                slug="development",
                downloads=1,
                share=1.0,
                categories=(CategoryShare(slug="web", downloads=1, share=1.0),),
            ),
        ),
        movers_up=(mover,),
        movers_down=(),
        newcomers=(),
        python_versions=(),
        python_unknown_share=0.0,
        python_other_share=0.0,
        timeline=(),
    )


def build(out, pages=None, data=None, years=None):
    render_site(
        [view()] if pages is None else pages,
        out,
        years=(year(),) if years is None else years,
        labels=LABELS,
        browse=data or browse(),
    )


def read(out, path, lang="en") -> str:
    return (out / lang / path / "index.html").read_text()


def test_navigation_reaches_the_new_sections(tmp_path):
    build(tmp_path)

    html = read(tmp_path, "library")

    assert 'href="/en/library/" aria-current="page">Libraries' in html
    assert 'href="/en/compare/"' in html and 'href="/en/python/"' in html


def test_the_catalog_lists_each_library_with_its_figures_and_trend(tmp_path):
    build(tmp_path)

    english, spanish = read(tmp_path, "library"), read(tmp_path, "library", "es")

    assert 'href="/en/library/fastapi/"' in english
    assert "1,000" in english and "1.000" in spanish
    assert '<polyline points="' in english
    assert "Web development" in english and "Desarrollo web" in spanish


def test_a_row_without_enough_history_has_no_sparkline(tmp_path):
    build(tmp_path, data=browse(row(trend=(0.1,))))

    assert "<polyline" not in read(tmp_path, "library")


def test_rows_and_controls_are_ready_for_the_tag_filter(tmp_path):
    build(tmp_path, data=browse(row(tags=("async", "typed"))))

    html = read(tmp_path, "library")

    assert 'data-tags="async typed"' in html
    assert 'data-tag="async"' in html and "Async" in html
    assert re.search(r'<script src="/static/filter\.js\?v=[0-9a-f]{12}" defer>', html)


def test_the_catalog_has_a_search_by_name_next_to_the_tag_filter(tmp_path):
    """Feedback externo (2026-12-11): con 500 librerías no se encontraba buscador ni filtros."""
    build(tmp_path, data=browse(row(project="Flask_SQLAlchemy")))

    for lang, label in (("en", "Search libraries"), ("es", "Buscar librerías")):
        html = read(tmp_path, "library", lang)
        controls = re.search(r'<search id="filters"[^>]*hidden>(.*?)</search>', html, re.S)
        assert controls, lang
        assert f'<label for="q">{label}</label>' in controls.group(1)
        assert re.search(r'<input type="search" id="q" name="q"[^>]*spellcheck="false"', html)
        assert 'data-tag="async"' in controls.group(1)
        assert 'data-name="flask-sqlalchemy"' in html
        assert 'href="#all-libraries"' in html and 'id="all-libraries"' in html


def test_the_library_page_starts_with_a_finder_that_suggests_libraries(tmp_path):
    """Pedido del usuario (2026-12-23): buscar una librería al principio de /library/, con
    sugerencias mientras se escribe, y abrir su ficha al elegirla."""
    build(tmp_path, data=browse(row(project="Flask_SQLAlchemy")))

    for lang, label, go in (("en", "Find a library", "Go"), ("es", "Buscar una librería", "Ir")):
        html = read(tmp_path, "library", lang)
        finder = re.search(r'<search id="finder" class="finder" hidden>(.*?)</search>', html, re.S)
        assert finder, lang
        body = finder.group(1)
        assert f'<label for="finder-q" id="finder-label">{label}</label>' in body
        combobox = re.search(r'<input type="text" id="finder-q"[^>]*>', body).group(0)
        for attribute in (
            'role="combobox"',
            'aria-autocomplete="list"',
            'aria-expanded="false"',
            'aria-controls="finder-list"',
            'aria-describedby="finder-hint"',
            'autocomplete="off"',
            'spellcheck="false"',
        ):
            assert attribute in combobox, (lang, attribute)
        listbox = r'<ul id="finder-list" role="listbox" aria-labelledby="finder-label"'
        assert re.search(listbox, body)
        assert f'<button type="submit">{go}</button>' in body
        assert 'id="finder-hint"' in body and 'id="finder-status" role="status"' in body
        finder, categories = html.index('id="finder"'), html.index('class="categories"')
        assert finder < categories < html.index('id="filters"')
        assert re.search(r'<script src="/static/finder\.js\?v=[0-9a-f]{12}" defer>', html)
        assert 'data-name="flask-sqlalchemy"' in html


def test_the_finder_is_only_on_the_library_page(tmp_path):
    build(tmp_path)

    for page in ("category/web", "domain/development", "compare", "python"):
        html = read(tmp_path, page)
        assert 'id="finder"' not in html and "finder.js" not in html, page


DESCRIBED_PAGES = ("library", "python", "compare", "domain/development", "category/web")


def meta_description(html: str) -> str:
    return re.search(r'<meta name="description" content="([^"]*)">', html).group(1)


def test_each_section_page_has_a_description_of_its_own_content(tmp_path):
    """Feedback externo (2026-12-11): /python/ heredaba la descripción del sitio, que habla de
    adopción de versiones, y esa página no la muestra."""
    build(tmp_path)

    for lang in ("en", "es"):
        home = meta_description((tmp_path / lang / "index.html").read_text())
        descriptions = {p: meta_description(read(tmp_path, p, lang)) for p in DESCRIBED_PAGES}
        assert home not in descriptions.values(), lang
        assert len(set(descriptions.values())) == len(DESCRIBED_PAGES), lang
        assert "adop" not in descriptions["python"].lower(), lang
    assert "Web development" in meta_description(read(tmp_path, "category/web"))
    assert "Desarrollo" in meta_description(read(tmp_path, "domain/development", "es"))


def test_domain_and_category_pages_show_share_per_year_and_their_libraries(tmp_path):
    build(tmp_path)

    domain, category = read(tmp_path, "domain/development"), read(tmp_path, "category/web")

    assert "<h1>Development</h1>" in domain and 'href="/en/category/web/"' in domain
    assert "<h1>Web development</h1>" in category and 'href="/en/domain/development/"' in category
    assert 'href="/en/library/fastapi/"' in category
    payload = json.loads(re.search(r'id="chart-share-data"[^>]*>(.*?)</script>', category, re.S)[1])
    assert payload["option"]["series"][0]["data"][0] == {"value": 50.0}
    assert payload["option"]["xAxis"]["data"] == ["2023", "2024 YTD"]


def test_the_python_page_lists_versions_with_their_support_status(tmp_path):
    build(tmp_path)

    english, spanish = read(tmp_path, "python"), read(tmp_path, "python", "es")

    assert "3.13" in english and "Oct 31, 2029" in english and "31 oct 2029" in spanish
    assert "Security fixes only" in english and "End of life" in english
    assert "Not published" in english
    assert "Solo seguridad" in spanish and "Sin soporte" in spanish
    assert english.count('class="bar') == 2


def test_each_version_with_highlights_shows_them_with_their_source(tmp_path):
    build(tmp_path)

    english, spanish = read(tmp_path, "python"), read(tmp_path, "python", "es")

    assert "Free-threaded build" in english and "Compilación sin GIL" in spanish
    assert f'href="https://peps.python.org/pep-0703/" {EXTERNAL}>PEP 703</a>' in english
    release = "https://www.python.org/downloads/release/python-3139/"
    assert f'href="{release}" {EXTERNAL}>3.13.9</a>' in english


def test_pep_titles_are_escaped_and_marked_as_english(tmp_path):
    build(tmp_path)

    spanish = read(tmp_path, "python", "es")

    assert "<script>alert(1)" not in spanish
    assert "&lt;script&gt;alert(1)&lt;/script&gt; JIT" in spanish
    assert re.search(
        r'<ul lang="en">\s*<li><a href="https://peps.python.org/pep-0703/" '
        + re.escape(EXTERNAL)
        + ">",
        spanish,
    )
    assert "PEPs de esta versión (2)" in spanish


def test_the_next_version_is_shown_as_in_development(tmp_path):
    build(tmp_path)

    english, spanish = read(tmp_path, "python"), read(tmp_path, "python", "es")

    assert "In development · may change" in english
    assert "En desarrollo · puede cambiar" in spanish
    assert "Template strings" in english and "drafts: 4" in english


def test_versions_without_highlights_go_to_the_earlier_versions_table(tmp_path):
    build(tmp_path)

    english = read(tmp_path, "python")
    earlier = english[english.index("Earlier versions") :]

    assert "3.8" in earlier and "2.5" in earlier and "3.13" not in earlier


def test_the_python_page_credits_its_sources_and_when_they_were_read(tmp_path):
    build(tmp_path)

    english, spanish = read(tmp_path, "python"), read(tmp_path, "python", "es")

    assert 'href="https://peps.python.org/"' in english and "CC0" in english
    assert 'href="https://endoflife.date/python"' in english
    assert 'read on <time datetime="2026-11-30">Nov 30, 2026</time>' in english
    assert 'consultados el <time datetime="2026-11-30">30 nov 2026</time>' in spanish


def test_the_home_page_says_through_which_day_the_data_goes(tmp_path):
    render_site(
        [view()],
        tmp_path,
        years=(year(),),
        labels=LABELS,
        browse=browse(),
        as_of=date(2026, 11, 25),
    )

    english, spanish = read(tmp_path, ""), read(tmp_path, "", "es")

    assert (
        '<p class="as-of">Data through <time datetime="2026-11-25">Nov 25, 2026</time></p>'
        in english
    )
    assert (
        '<p class="as-of">Datos hasta el <time datetime="2026-11-25">25 nov 2026</time></p>'
        in spanish
    )


def test_a_year_label_never_collides_with_today_on_the_lifecycle():
    releases = ReleasesView(
        as_of=date(2028, 1, 2),
        releases=(
            ReleaseRow(
                version="3.8",
                released=date(2019, 1, 1),
                end_of_life=date(2031, 1, 1),
                status="supported",
            ),
        ),
    )

    drawn = svg.lifecycle(releases)

    assert all(abs(x - drawn.today_x) > 48 for _, x in drawn.ticks)
    assert drawn.ticks


def test_the_compare_page_has_its_controls_and_script(tmp_path):
    build(tmp_path)

    html = read(tmp_path, "compare")

    assert 'id="compare-chart"' in html and 'id="compare-table"' in html
    assert re.search(r'<script src="/static/compare\.js\?v=[0-9a-f]{12}" defer>', html)
    assert "<noscript>" in html
    assert "<form" not in html


def test_compare_data_has_only_closed_months_and_an_index(tmp_path):
    build(tmp_path)

    series = json.loads((tmp_path / "data" / "library" / "fastapi.json").read_text())
    index = json.loads((tmp_path / "data" / "library" / "index.json").read_text())

    assert series == {
        "project": "fastapi",
        "months": ["2024-02-01", "2024-03-01"],
        "downloads": [40, None],
        "share": [4.0, None],
    }
    assert index == [{"project": "fastapi", "slug": "fastapi"}]


def test_the_compare_index_goes_from_most_to_least_downloaded_in_the_last_closed_month(tmp_path):
    def month(downloads):
        return MonthPoint(
            month=date(2024, 2, 1), downloads=downloads, status="complete", coverage=FULL
        )

    pages = [
        view("aaa", last_closed_month=month(5)),
        view("zzz", last_closed_month=month(90)),
        view("bbb", last_closed_month=None),
        view("mmm", last_closed_month=month(90)),
    ]
    build(tmp_path, pages=pages, data=browse(*(row(p.project) for p in pages)))

    index = json.loads((tmp_path / "data" / "library" / "index.json").read_text())

    assert [item["project"] for item in index] == ["mmm", "zzz", "aaa", "bbb"]


def test_a_hostile_project_name_stays_inside_the_data_directory(tmp_path):
    build(tmp_path, pages=[view("../../evil")], data=browse(row("../../evil")))

    assert not (tmp_path.parent / "evil.json").exists()
    assert len(list((tmp_path / "data" / "library").glob("*.json"))) == 2


def test_the_home_page_adds_movers_and_the_domains(tmp_path):
    build(tmp_path)

    html = read(tmp_path, "")

    assert 'href="/en/library/fastapi/"' in html and "+1.25" in html
    assert "<polyline" in html
    assert 'href="/en/domain/development/"' in html


def test_the_home_page_shows_the_share_that_orders_the_domains(tmp_path):
    build(tmp_path)

    english, spanish = read(tmp_path, ""), read(tmp_path, "", "es")

    assert re.search(r'href="/en/domain/development/".*?<b>75\.000%</b>', english)
    assert re.search(r'href="/es/domain/development/".*?<b>75,000 %</b>', spanish)


def test_a_domain_without_shares_shows_no_share_on_the_home_page(tmp_path):
    data = browse()
    empty = data.domains[0].model_copy(update={"shares": ()})

    build(tmp_path, data=data.model_copy(update={"domains": (empty,)}))

    html = read(tmp_path, "")
    assert 'href="/en/domain/development/"' in html
    assert "75.000%" not in html


def shares(*values) -> tuple[YearShare, ...]:
    years = (2025, 2026)[-len(values) :]
    return tuple(
        YearShare(year=y, status="ytd" if y == 2026 else "closed", share=v)
        for y, v in zip(years, values, strict=True)
    )


def two_domains() -> BrowseView:
    """Dos dominios donde el orden por dominio no es el orden por categoría."""
    web = CategoryPage(slug="web", domain="development", shares=shares(0.30), rows=(row(),))
    testing = CategoryPage(slug="testing", domain="development", shares=shares(0.20), rows=())
    cloud = CategoryPage(slug="cloud", domain="infrastructure", shares=shares(0.10, 0.50), rows=())
    development = DomainPage(slug="development", shares=shares(0.5), categories=(web, testing))
    infra = DomainPage(slug="infrastructure", shares=shares(0.5), categories=(cloud,))
    return browse().model_copy(update={"domains": (development, infra)})


def categories_section(html: str) -> str:
    return re.search(r'<section class="categories">(.*?)</section>', html, re.S)[1]


def test_the_library_page_lists_every_category_by_domain_with_its_figures(tmp_path):
    build(tmp_path, data=two_domains())

    english = categories_section(read(tmp_path, "library"))
    spanish = categories_section(read(tmp_path, "library", "es"))

    assert re.search(r'href="/en/domain/development/">Development</a><b>50\.000%</b>', english)
    assert re.search(
        r'href="/en/category/web/">Web development</a><span class="note">1</span><b>30\.000%</b>',
        english,
    )
    assert 'href="/en/category/testing/"' in english and 'href="/en/category/cloud/"' in english
    assert 'href="/es/category/web/">Desarrollo web</a>' in spanish and "30,000 %" in spanish


def test_the_library_page_puts_every_category_in_one_ranking(tmp_path):
    build(tmp_path, data=two_domains())

    html = categories_section(read(tmp_path, "library"))
    ranking = re.search(r"<details.*?</details>", html, re.S)[0]

    links = re.findall(r'href="/en/category/([a-z]+)/"', ranking)
    assert links == ["cloud", "web", "testing"]
    assert "<summary>All 3 categories, largest first</summary>" in ranking


def test_ranking_bars_are_measured_against_the_largest_category(tmp_path):
    build(tmp_path, data=two_domains())

    ranking = re.search(r"<details.*?</details>", read(tmp_path, "library"), re.S)[0]

    widths = re.findall(r'<rect class="d-[a-z-]+" width="([0-9.]+)"', ranking)
    assert widths == ["100.0", "60.0", "40.0"]


def test_a_tiny_share_still_draws_a_bar_and_a_category_without_data_draws_none(tmp_path):
    data = two_domains()
    tiny = data.domains[0].categories[1].model_copy(update={"shares": shares(0.00003)})
    empty = data.domains[1].categories[0].model_copy(update={"shares": ()})
    development = data.domains[0].model_copy(
        update={"categories": (data.domains[0].categories[0], tiny)}
    )
    infra = data.domains[1].model_copy(update={"categories": (empty,)})

    build(tmp_path, data=data.model_copy(update={"domains": (development, infra)}))

    ranking = re.search(r"<details.*?</details>", read(tmp_path, "library"), re.S)[0]
    assert re.findall(r'<rect class="d-[a-z-]+" width="([0-9.]+)"', ranking) == ["100.0", "0.5"]
    assert re.findall(r'href="/en/category/([a-z]+)/"', ranking) == ["web", "testing", "cloud"]


def test_the_category_share_states_its_year(tmp_path):
    build(tmp_path, data=two_domains())

    english = categories_section(read(tmp_path, "library"))
    spanish = categories_section(read(tmp_path, "library", "es"))

    assert "Share of catalog downloads in 2026, year to date." in english
    assert "Cuota de las descargas del catálogo en 2026, año en curso." in spanish


def test_the_library_page_places_itself_in_the_catalog(tmp_path):
    build(tmp_path)

    html = read(tmp_path, "library/fastapi")

    assert 'href="/en/domain/development/"' in html and 'href="/en/category/web/"' in html
    assert 'href="/en/library/?tag=async"' in html
    assert 'class="library domain-development"' in html
    assert 'href="https://github.com/fastapi/fastapi" rel="noopener noreferrer"' in html


def test_renames_link_both_ways_and_are_never_added_up(tmp_path):
    build(tmp_path, pages=[view(renamed_from="old", renamed_to="new")])

    html = read(tmp_path, "library/fastapi")

    assert 'href="/en/library/old/"' in html and 'href="/en/library/new/"' in html


def share_payload(html):
    return json.loads(re.search(r'id="chart-share-data"[^>]*>(.*?)</script>', html, re.S)[1])


def test_the_library_page_charts_closed_months_of_share(tmp_path):
    build(tmp_path)

    payload = share_payload(read(tmp_path, "library/fastapi"))

    assert payload["option"]["series"][0]["data"] == [["2024-02-01", 4.0], ["2024-03-01", None]]
    assert payload["format"] == "percent"


def stars():
    points = (
        StarPoint(week=date(2024, 1, 7), stars=10),
        StarPoint(week=date(2024, 1, 14), stars=15),
    )
    return StarsView(repo="fastapi/fastapi", total=15, points=points, shared_with=())


def test_stars_have_their_own_chart_and_method_note(tmp_path):
    build(tmp_path, pages=[view(stars=stars())])

    html = read(tmp_path, "library/fastapi")
    payload = json.loads(re.search(r'id="chart-stars-data"[^>]*>(.*?)</script>', html, re.S)[1])

    assert payload["option"]["series"][0]["data"][-1] == ["2024-01-14", 15]
    assert "net" in html
    assert "15" in html


def test_a_shared_repo_is_stated(tmp_path):
    shared = stars().model_copy(update={"shared_with": ("fastapi-cli",)})
    build(tmp_path, pages=[view(stars=shared)])

    assert 'href="/en/library/fastapi-cli/"' in read(tmp_path, "library/fastapi")


@pytest.mark.parametrize(
    ("changes", "english"),
    [
        ({"repo": None}, "No GitHub repository"),
        ({"repo": "a/b", "stars": None}, "No star data yet"),
    ],
)
def test_missing_stars_are_explained(tmp_path, changes, english):
    build(tmp_path, pages=[view(**changes)])

    assert english in read(tmp_path, "library/fastapi")


class Inline(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "style" or "style" in attributes:
            self.found.append(tag)
        if (
            tag == "script"
            and "src" not in attributes
            and attributes.get("type") != "application/json"
        ):
            self.found.append(tag)
        if any(name.startswith("on") for name in attributes):
            self.found.append(tag)


def test_no_page_has_inline_script_or_style(tmp_path):
    build(tmp_path, pages=[view(stars=stars())])

    pages = list(tmp_path.rglob("index.html"))

    assert len(pages) >= 14
    for page in pages:
        parser = Inline()
        parser.feed(page.read_text())
        assert parser.found == [], page


def test_external_names_are_escaped_in_listings(tmp_path):
    build(tmp_path, data=browse(row("<script>alert(1)</script>")))

    html = read(tmp_path, "library")

    assert "<script>alert" not in html and "&lt;script&gt;alert" in html


def test_long_package_names_break_only_after_their_separators(tmp_path):
    build(tmp_path, data=browse(row("jsonschema-specifications"), row("zope.interface")))

    html = read(tmp_path, "library")

    assert ">jsonschema-<wbr>specifications</a>" in html
    assert ">zope.<wbr>interface</a>" in html


def test_breaking_a_name_still_escapes_it(tmp_path):
    build(tmp_path, data=browse(row("x-<img src=y>")))

    html = read(tmp_path, "library")

    assert "x-<wbr>&lt;img src=y&gt;" in html
    assert "<img src=y>" not in html


def test_the_catalog_table_scrolls_by_itself_with_a_name_and_keyboard_focus(tmp_path):
    build(tmp_path)

    html = read(tmp_path, "library")

    assert '<div class="scroll" role="region" aria-label="Libraries" tabindex="0">' in html


def test_a_trimmed_series_says_what_was_left_out(tmp_path):
    build(tmp_path, pages=[view(earlier_downloads=5786)])

    english, spanish = read(tmp_path, "library/fastapi"), read(tmp_path, "library/fastapi", "es")

    assert "5,786 downloads" in english and "no longer on PyPI" in english
    assert "5.786 descargas" in spanish and "ya no están en PyPI" in spanish


def test_a_whole_series_has_no_trimming_note(tmp_path):
    build(tmp_path)

    assert "no longer on PyPI" not in read(tmp_path, "library/fastapi")


def test_python_page_dates_are_time_elements_not_escaped_text(tmp_path):
    build(tmp_path)

    english = read(tmp_path, "python")

    assert 'Released <time datetime="2024-10-07">Oct 7, 2024</time>' in english
    assert "&lt;time" not in english


def test_before_the_first_pep_capture_the_page_omits_the_read_date(tmp_path):
    data = browse().model_copy(update={"python": python_view(consulted={})})
    build(tmp_path, data=data)

    english = read(tmp_path, "python")

    assert "endoflife.date</a>." in english and "read on" not in english


def test_the_methodology_names_the_new_python_sources(tmp_path):
    build(tmp_path)

    english = read(tmp_path, "methodology")
    spanish = read(tmp_path, "methodology", "es")

    assert "peps.python.org" in english and "never authors" in english
    assert "nunca autores" in spanish and "manda el catálogo" in spanish


def test_the_methodology_says_who_writes_the_library_guides(tmp_path):
    build(tmp_path)

    assert "written by eco-py" in read(tmp_path, "methodology")
    assert "las redacta eco-py" in read(tmp_path, "methodology", "es")


GUIDE = GuideView(
    use={"en": "Build HTTP APIs.", "es": "Construir APIs HTTP."},
    solves={"en": "Validating by hand.", "es": "Validar a mano."},
    why={"en": "Types become docs.", "es": "Los tipos son la documentación."},
    example='if n < 3:\n    print("<b>")',
    docs="https://fastapi.tiangolo.com/",
)


def test_the_library_page_explains_the_library_in_each_language(tmp_path):
    build(tmp_path, pages=[view(guide=GUIDE)])

    english, spanish = read(tmp_path, "library/fastapi"), read(tmp_path, "library/fastapi", "es")

    assert "What it is for" in english and "Build HTTP APIs." in english
    assert "Para qué sirve" in spanish and "Construir APIs HTTP." in spanish
    assert "Validar a mano." in spanish and "Los tipos son la documentación." in spanish
    assert 'href="https://fastapi.tiangolo.com/" rel="noopener noreferrer"' in spanish


def test_the_example_is_shown_as_escaped_highlighted_code_that_is_not_translated(tmp_path):
    build(tmp_path, pages=[view(guide=GUIDE)])

    html = read(tmp_path, "library/fastapi", "es")

    code = (
        '<span class="tok-k">if</span> n &lt; <span class="tok-n">3</span>:\n'
        '    <span class="tok-f">print</span>(<span class="tok-s">&#34;&lt;b&gt;&#34;</span>)'
    )
    assert f'<code lang="en" translate="no">{code}</code>' in html
    assert "<b>" not in html


def test_each_color_of_the_example_has_its_rule_in_both_themes():
    css = (STATIC / "site.css").read_text(encoding="utf-8")

    for kind in KINDS:
        assert f".tok-{kind} {{" in css, kind
        assert css.count(f"--code-{kind}:") == 3, kind


def test_a_library_without_guide_has_no_guide_section(tmp_path):
    build(tmp_path)

    assert 'class="guide"' not in read(tmp_path, "library/fastapi")
