"""Render estático de la ficha: HTML generado a partir de modelos de vista fijos."""

import hashlib
import json
import os
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import pytest

from ecopy.models import (
    CategoryShare,
    Coverage,
    DomainShare,
    LibraryView,
    MonthPoint,
    Mover,
    Newcomer,
    PythonVersionShare,
    SiteStatus,
    TimelineEvent,
    VolumeView,
    YearTotal,
    YearView,
)
from ecopy.site import i18n, render_site
from ecopy.site import methodology as methodology_texts
from ecopy.site import render as site_render

SNAPSHOTS = Path(__file__).parent / "snapshots"
NEW_TAB = 'target="_blank" aria-describedby="new-tab"'
EXTERNAL = f'rel="noopener noreferrer" {NEW_TAB}'


def unversioned(html: str) -> str:
    """Las instantáneas no dependen del contenido de CSS y JS: su versión la prueba otro test."""
    return re.sub(r"\?v=[0-9a-f]{12}", "", html)


FULL = Coverage(expected=31, gap=0, degraded=0)


def view(project: str = "fastapi") -> LibraryView:
    months = (
        MonthPoint(month=date(2024, 1, 1), downloads=35_561_750, status="complete", coverage=FULL),
        MonthPoint(month=date(2024, 2, 1), downloads=None, status="complete", coverage=FULL),
        MonthPoint(month=date(2024, 3, 1), downloads=40_000_000, status="complete", coverage=FULL),
        MonthPoint(month=date(2024, 4, 1), downloads=1_000, status="in_progress", coverage=FULL),
    )
    return LibraryView(
        project=project,
        first_date=date(2024, 1, 1),
        last_closed_month=months[2],
        monthly=months,
        yearly=(
            YearTotal(
                year=2016,
                downloads=1_234,
                status="source_gap",
                coverage=Coverage(expected=366, gap=98, degraded=1),
            ),
            YearTotal(
                year=2018,
                downloads=2_000,
                status="package_start",
                coverage=Coverage(expected=24, gap=0, degraded=0),
            ),
            YearTotal(
                year=2019,
                downloads=3_000,
                status="degraded",
                coverage=Coverage(expected=365, gap=0, degraded=3),
            ),
            YearTotal(year=2023, downloads=4_000, status="complete", coverage=FULL),
            YearTotal(year=2024, downloads=75_562_750, status="in_progress", coverage=FULL),
        ),
    )


def page(out, lang: str = "en", project: str = "fastapi") -> str:
    return (out / lang / "library" / project / "index.html").read_text()


def test_each_library_gets_a_page_per_language_with_localized_figures(tmp_path):
    render_site([view()], tmp_path)

    english, spanish = page(tmp_path, "en"), page(tmp_path, "es")

    assert '<html lang="en">' in english and '<html lang="es">' in spanish
    assert "<h1>fastapi</h1>" in english
    assert "75,562,750" in english and "75.562.750" in spanish


def test_year_status_and_data_gaps_are_labelled_in_each_language(tmp_path):
    render_site([view()], tmp_path)

    english, spanish = page(tmp_path, "en"), page(tmp_path, "es")

    assert "Source gaps (268 of 366 days)" in english
    assert "Huecos de la fuente (268 de 366 días)" in spanish
    assert "Since first release" in english and "Desde el primer release" in spanish
    assert "Degraded days (3)" in english and "Días degradados (3)" in spanish
    assert "Year to date" in english and "Año en curso" in spanish
    assert "No data" in english and "Sin datos" in spanish


def test_pages_link_to_the_other_language(tmp_path):
    render_site([view()], tmp_path)

    assert 'href="/es/library/fastapi/"' in page(tmp_path, "en")
    assert 'href="/en/library/fastapi/"' in page(tmp_path, "es")


def test_external_project_name_is_escaped_and_cannot_leave_the_output(tmp_path):
    out = tmp_path / "site"

    render_site([view("../<script>alert(1)</script>")], out)

    written = [p for p in tmp_path.rglob("index.html") if p.parent.name != "methodology"]
    assert len(written) == 2
    assert all(out in p.parents for p in written)
    html = written[0].read_text()
    assert "<script>alert(1)" not in html
    assert "&lt;script&gt;alert(1)" in html


class InlineContent(HTMLParser):
    """Junta lo que la CSP bloquearía: scripts y estilos en línea."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "style" or "style" in attributes:
            self.found.append(f"estilo en <{tag}>")
        is_data = attributes.get("type") == "application/json"
        if tag == "script" and "src" not in attributes and not is_data:
            self.found.append("script en línea")
        if any(name.startswith("on") for name in attributes):
            self.found.append(f"handler en <{tag}>")


def test_headers_file_declares_the_strict_csp(tmp_path):
    render_site([view()], tmp_path)

    headers = (tmp_path / "_headers").read_text()

    assert headers.startswith("/*\n")
    assert "default-src 'none'" in headers
    assert "script-src 'self'" in headers
    assert "style-src 'self'" in headers
    assert "frame-ancestors 'none'" in headers


@pytest.mark.parametrize("lang", ["en", "es"])
def test_pages_have_no_inline_script_or_style(tmp_path, lang):
    render_site([view()], tmp_path)
    parser = InlineContent()

    parser.feed(page(tmp_path, lang))

    assert parser.found == []


def test_echarts_and_its_license_are_served_from_the_site(tmp_path):
    render_site([view()], tmp_path)
    vendor = tmp_path / "static" / "vendor"

    library = (vendor / "echarts-6.1.0.common.min.js").read_bytes()

    assert hashlib.sha256(library).hexdigest() == (
        "61f13280aba3161f77fc801bf5f9c786f55f10432153a0683fc5cc0700b013d5"
    )
    assert (vendor / "ECHARTS-LICENSE.txt").exists()
    assert (vendor / "ECHARTS-NOTICE.txt").exists()
    script = r'<script src="/static/vendor/echarts-6\.1\.0\.common\.min\.js\?v=[0-9a-f]{12}" defer>'
    assert re.search(script, page(tmp_path))


def test_build_fails_if_the_bundled_echarts_does_not_match_its_hash(tmp_path, monkeypatch):
    monkeypatch.setattr(site_render, "ECHARTS_SHA256", "0" * 64)

    with pytest.raises(site_render.AssetIntegrityError):
        render_site([view()], tmp_path)


def chart(html: str) -> dict:
    data = re.search(r'<script id="chart-data" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(data.group(1))


def test_the_line_stops_at_the_last_closed_month_and_keeps_gaps(tmp_path):
    render_site([view()], tmp_path)

    series = chart(page(tmp_path))["option"]["series"]

    assert len(series) == 1
    assert series[0]["data"] == [
        ["2024-01-01", 35_561_750],
        ["2024-02-01", None],
        ["2024-03-01", 40_000_000],
        ["2024-04-01", None],
    ]


def test_the_month_in_progress_is_a_band_with_its_partial_value(tmp_path):
    render_site([view()], tmp_path)

    payload = chart(page(tmp_path))

    band = payload["option"]["series"][0]["markArea"]["data"]
    assert band == [[{"xAxis": "2024-04-01"}, {"xAxis": "2024-05-01"}]]
    assert payload["option"]["xAxis"]["max"] == "2024-05-01"
    assert payload["inProgress"] == {"month": "2024-04-01", "downloads": 1_000}


def test_the_month_in_progress_is_explained_in_days(tmp_path):
    months = list(view().monthly)
    partial = Coverage(expected=8, gap=0, degraded=0)
    months[-1] = months[-1].model_copy(update={"coverage": partial})

    render_site([view().model_copy(update={"monthly": tuple(months)})], tmp_path)

    assert "2024-04 in progress: 1,000 downloads in 8 of 30 days" in page(tmp_path)
    assert "2024-04 en curso: 1.000 descargas en 8 de 30 días" in page(tmp_path, "es")


def test_a_series_without_a_month_in_progress_has_no_band(tmp_path):
    months = (MonthPoint(month=date(2024, 1, 1), downloads=5, status="complete", coverage=FULL),)
    closed_only = view().model_copy(update={"monthly": months, "last_closed_month": months[0]})

    render_site([closed_only], tmp_path)

    payload = chart(page(tmp_path))
    assert "markArea" not in payload["option"]["series"][0]
    assert payload["inProgress"] is None


def test_discontinuities_are_marked_on_the_chart(tmp_path):
    marked = view().model_copy(update={"discontinuities": (date(2024, 2, 15),)})

    render_site([marked], tmp_path)

    mark = chart(page(tmp_path))["option"]["series"][0]["markLine"]
    assert mark["data"] == [{"xAxis": "2024-02-15"}]
    assert mark["label"]["formatter"] == "discontinuity"
    assert mark["label"]["position"] == "end"


def test_chart_data_cannot_break_out_of_its_script_tag(tmp_path, monkeypatch):
    labels = dict(site_render.TEXTS["en"], no_data="</script><img src=x>")
    monkeypatch.setitem(site_render.TEXTS, "en", labels)

    render_site([view()], tmp_path)

    assert "</script><img" not in page(tmp_path)
    assert chart(page(tmp_path))["labels"]["noData"] == "</script><img src=x>"


@pytest.mark.parametrize("lang", ["en", "es"])
def test_page_matches_its_snapshot(tmp_path, lang):
    render_site([view()], tmp_path)
    snapshot = SNAPSHOTS / f"library-{lang}.html"

    if os.environ.get("UPDATE_SNAPSHOTS"):
        snapshot.write_text(unversioned(page(tmp_path, lang)))

    assert unversioned(page(tmp_path, lang)) == snapshot.read_text()


@pytest.mark.parametrize("name", ["..", "."])
def test_a_dot_project_name_stays_inside_the_library_directory(tmp_path, name):
    render_site([view(name)], tmp_path)

    assert not (tmp_path / "en" / "index.html").exists()
    assert not (tmp_path / "en" / "library" / "index.html").exists()
    assert len(list((tmp_path / "en" / "library").glob("*/index.html"))) == 1


def test_a_failed_update_is_announced_in_each_language_with_the_last_good_date(tmp_path):
    render_site([view()], tmp_path, status=SiteStatus(date(2024, 2, 1), failed=True))

    english, spanish = page(tmp_path, "en"), page(tmp_path, "es")

    assert "Update failed" in english and "2024-02-01" in english
    assert "Actualización fallida" in spanish and "2024-02-01" in spanish


def test_a_healthy_site_shows_its_last_update_and_no_notice(tmp_path):
    render_site([view()], tmp_path, status=SiteStatus(date(2024, 2, 1), failed=False))

    english = page(tmp_path)

    assert "Update failed" not in english
    assert "Last updated" in english and "2024-02-01" in english


def test_a_failure_without_a_good_date_still_warns(tmp_path):
    render_site([view()], tmp_path, status=SiteStatus(None, failed=True))

    assert "Update failed" in page(tmp_path)


LABELS = {
    "development": {"en": "Development", "es": "Desarrollo"},
    "web": {"en": "Web development", "es": "Desarrollo web"},
    "testing": {"en": "Testing", "es": "Testing"},
}


def year(number: int = 2024, status: str = "closed", **changes) -> YearView:
    base = {
        "year": number,
        "status": status,
        "methodology_version": 1,
        "period_start": date(number, 1, 1),
        "period_end": date(number, 12, 31),
        "previous_start": date(number - 1, 1, 1),
        "previous_end": date(number - 1, 12, 31),
        "coverage": Coverage(expected=366, gap=0, degraded=0),
        "volume": VolumeView(total=9_000, previous=6_000, growth=0.5, discontinuities=()),
        "catalog_share": 0.68,
        "domains": (
            DomainShare(
                slug="development",
                downloads=100,
                share=1.0,
                categories=(
                    CategoryShare(slug="web", downloads=75, share=0.75),
                    CategoryShare(slug="testing", downloads=25, share=0.25),
                ),
            ),
        ),
        "movers_up": (
            Mover(
                project="fastapi",
                category="web",
                share=0.2,
                share_change=1.25,
                rank=3,
                rank_change=2,
            ),
        ),
        "movers_down": (
            Mover(
                project="flask",
                category="web",
                share=0.1,
                share_change=-0.5,
                rank=8,
                rank_change=None,
            ),
        ),
        "newcomers": (Newcomer(project="uvicorn", category="web", rank=42),),
        "python_versions": (
            PythonVersionShare(version="3.12", downloads=75, share=0.75),
            PythonVersionShare(version="3.9", downloads=25, share=0.25),
        ),
        "python_unknown_share": 0.05,
        "python_other_share": 0.001,
        "timeline": (TimelineEvent(date=date(2024, 10, 7), version="3.13", kind="release"),),
    }
    return YearView(**{**base, **changes})


def year_page(out, number: int = 2024, lang: str = "en") -> str:
    return (out / lang / "year" / str(number) / "index.html").read_text()


def render_years(out, *views) -> None:
    render_site([], out, years=views or (year(),), labels=LABELS)


def test_each_year_gets_a_page_per_language_with_localized_figures(tmp_path):
    render_years(tmp_path)

    english, spanish = year_page(tmp_path), year_page(tmp_path, lang="es")

    assert "<h1>2024</h1>" in english
    assert "9,000" in english and "9.000" in spanish
    assert "75.000%" in english and "75,000 %" in spanish
    assert "Web development" in english and "Desarrollo web" in spanish


def test_a_year_page_shows_movers_newcomers_versions_and_timeline(tmp_path):
    render_years(tmp_path)

    english = year_page(tmp_path)

    assert "fastapi" in english and "+1.250" in english and "+2" in english
    assert "flask" in english and "-0.500" in english
    assert "uvicorn" in english and "#42" in english
    assert "3.12" in english and "3.13" in english
    assert 'href="/en/library/fastapi/"' in english


def test_the_year_page_states_its_methodology_and_catalog_coverage(tmp_path):
    render_years(tmp_path)

    english, spanish = year_page(tmp_path), year_page(tmp_path, lang="es")

    assert "Methodology version 1" in english and "Versión metodológica 1" in spanish
    assert "68.000%" in english and "68,000 %" in spanish


def test_volume_always_carries_its_warning(tmp_path):
    render_years(tmp_path)

    assert "not a measure of real users" in year_page(tmp_path)
    assert "no mide usuarios reales" in year_page(tmp_path, lang="es")


def test_growth_is_shown_when_comparable(tmp_path):
    render_years(tmp_path)

    assert "+50.000%" in year_page(tmp_path)


COUNT_CHANGE = date(2026, 8, 24)


def test_a_year_that_mixes_two_counts_flags_its_shares_and_movers(tmp_path):
    marked = year(2026, share_breaks=(COUNT_CHANGE,), mover_breaks=(COUNT_CHANGE,))
    render_years(tmp_path, marked)

    english, spanish = year_page(tmp_path, 2026), year_page(tmp_path, 2026, "es")

    assert '<th scope="col">Share †</th>' in english
    assert '<th scope="col">Cuota †</th>' in spanish
    assert english.count("Change (share points) †</th>") == 2
    assert spanish.count("Cambio (puntos de cuota) †</th>") == 2
    note = re.search(r'<p class="note">† 2026 mixes two ways of counting: [^\n]*</p>', english)
    assert note and '<time datetime="2026-08-24">2026-08-24</time>' in note.group()
    assert 'href="/en/methodology/"' in note.group()
    assert english.count('<p class="note">†') == 1
    assert '<p class="note">† 2026 mezcla dos formas de contar: ' in spanish
    assert "Its shares are not fully comparable" in note.group()
    assert "Sus cuotas no son del todo comparables" in spanish


def test_the_year_after_flags_only_its_movers(tmp_path):
    render_years(tmp_path, year(2027, mover_breaks=(COUNT_CHANGE,)))

    english, spanish = year_page(tmp_path, 2027), year_page(tmp_path, 2027, "es")

    assert '<th scope="col">Share</th>' in english
    assert english.count("Change (share points) †</th>") == 2
    note = re.search(r'<p class="note">† [^\n]*</p>', english)
    assert note and "compared with 2026" in note.group()
    assert '<time datetime="2026-08-24">2026-08-24</time>' in note.group()
    assert "These changes are not fully comparable" in note.group()
    assert "comparan con 2026" in spanish


def test_a_year_with_comparable_counts_has_no_mark(tmp_path):
    render_years(tmp_path)

    for lang in ("en", "es"):
        assert "†" not in year_page(tmp_path, lang=lang)


def test_the_home_marks_the_column_of_a_year_that_mixes_two_counts(tmp_path):
    marked = year(2026, status="ytd", share_breaks=(COUNT_CHANGE,), mover_breaks=(COUNT_CHANGE,))
    render_years(tmp_path, year(2025), marked)

    english = (tmp_path / "en" / "index.html").read_text()
    spanish = (tmp_path / "es" / "index.html").read_text()

    assert re.search(r'<text class="yr"[^>]*>2026†</text>', english)
    assert re.search(r'<text class="yr"[^>]*>&#39;26†</text>', english)
    assert re.search(r'<text class="yr"[^>]*>2025</text>', english)
    assert '<p class="note">† 2026 mixes two ways of counting: ' in english
    assert '<p class="note">† 2026 mezcla dos formas de contar: ' in spanish


def test_the_home_has_no_mark_without_a_mixed_year(tmp_path):
    render_years(tmp_path, year(2024), year(2025))

    assert "†" not in (tmp_path / "en" / "index.html").read_text()


def test_a_discontinuity_replaces_the_growth_with_its_explanation(tmp_path):
    volume = VolumeView(
        total=9_000,
        previous=6_000,
        growth=None,
        discontinuities=(date(2018, 7, 27),),
    )

    render_years(tmp_path, year(2018, volume=volume))

    english = year_page(tmp_path, 2018)
    assert "+50.000%" not in english
    assert "2018-07-27" in english
    assert "Growth is not shown" in english


def test_a_year_in_progress_says_what_it_compares(tmp_path):
    view = year(
        2026,
        status="ytd",
        period_end=date(2026, 11, 8),
        previous_start=date(2025, 1, 1),
        previous_end=date(2025, 11, 8),
    )

    render_years(tmp_path, view)

    english, spanish = year_page(tmp_path, 2026), year_page(tmp_path, 2026, "es")
    assert "Year to date" in english and "2025-11-08" in english
    assert "Año en curso" in spanish


def test_the_first_year_explains_why_it_has_no_movers(tmp_path):
    view = year(
        2017,
        previous_start=None,
        previous_end=None,
        volume=VolumeView(total=5, previous=None, growth=None, discontinuities=()),
        movers_up=(),
        movers_down=(),
        newcomers=(),
    )

    render_years(tmp_path, view)

    assert "no complete previous year" in year_page(tmp_path, 2017)


def test_year_pages_link_to_each_other_and_to_the_other_language(tmp_path):
    render_years(tmp_path, year(2023), year(2024))

    english = year_page(tmp_path, 2024)

    assert 'href="/en/year/2023/"' in english
    assert 'href="/es/year/2024/"' in english


def test_the_language_index_lists_the_years(tmp_path):
    render_years(tmp_path, year(2023), year(2024))

    index = (tmp_path / "en" / "index.html").read_text()

    assert 'href="/en/year/2024/"' in index and 'href="/en/year/2023/"' in index


def test_every_page_has_the_header_with_home_navigation_and_language(tmp_path):
    render_site([view()], tmp_path, years=(year(),), labels=LABELS)

    for html in (page(tmp_path), year_page(tmp_path), (tmp_path / "en" / "index.html").read_text()):
        assert '<header class="site">' in html
        assert 'class="mark" href="/en/"' in html
        assert 'hreflang="es"' in html


def test_every_page_credits_its_author_with_links_to_their_profiles_and_the_source(tmp_path):
    render_site([view()], tmp_path, years=(year(),), labels=LABELS)
    texts = (("en", "Made by", "Source code"), ("es", "Hecho por", "Código fuente"))
    profiles = (
        ("https://github.com/AndresPampa", "GitHub"),
        ("https://www.instagram.com/andrespampa/", "Instagram"),
    )

    for lang, made_by, code in texts:
        pages = (
            page(tmp_path, lang),
            year_page(tmp_path, lang=lang),
            (tmp_path / lang / "index.html").read_text(),
        )
        for html in pages:
            footer = html[html.index('<footer class="site">') :]
            assert f"{made_by} AndresPampa" in footer
            for url, name in profiles:
                link = f'<a href="{url}" rel="me noopener noreferrer" {NEW_TAB}>{name}</a>'
                assert link in footer
            assert f'<a href="https://github.com/AndresPampa/ecopy" {EXTERNAL}>{code}</a>' in footer


def test_every_page_offers_the_theme_switch_named_in_each_language(tmp_path):
    render_site([view()], tmp_path, years=(year(),), labels=LABELS)
    texts = (
        ("en", "Switch to the dark theme", "Switch to the light theme"),
        ("es", "Cambiar al tema oscuro", "Cambiar al tema claro"),
    )

    for lang, to_dark, to_light in texts:
        pages = (
            page(tmp_path, lang),
            year_page(tmp_path, lang=lang),
            (tmp_path / lang / "index.html").read_text(),
        )
        for html in pages:
            header = html[html.index('<header class="site">') : html.index("</header>")]
            assert 'class="chip theme-toggle"' in header
            assert 'data-name-dark="Pythonista"' in header
            assert 'data-name-light="Pythoneer"' in header
            assert f'data-label-dark="{to_dark} (Pythonista)"' in header
            assert f'data-label-light="{to_light} (Pythoneer)"' in header


def test_the_theme_switch_stays_hidden_until_its_script_runs(tmp_path):
    render_site([view()], tmp_path)

    button = re.search(r"<button[^>]*theme-toggle[^>]*>", page(tmp_path)).group(0)

    assert " hidden" in button


def test_no_template_names_a_static_file_without_its_version():
    templates = Path(site_render.__file__).parent / "templates"

    literal = [t.name for t in templates.glob("*.html") if '"/static/' in t.read_text()]

    assert literal == []


def test_the_saved_theme_is_applied_by_a_blocking_script_from_the_site(tmp_path):
    render_site([view()], tmp_path)

    head = page(tmp_path)[: page(tmp_path).index("</head>")]

    assert re.search(r'<script src="/static/theme\.js\?v=[0-9a-f]{12}"></script>', head)
    assert (tmp_path / "static" / "theme.js").exists()


def test_the_dark_palette_is_the_same_for_the_system_and_for_the_switch():
    css = (site_render.STATIC / "site.css").read_text()

    def tokens(selector: str) -> list[str]:
        block = css[css.index(selector + " {") :]
        return re.findall(r"--[\w-]+: [^;]+;", block[: block.index("}")])

    from_system = tokens(':root:not([data-theme="light"])')

    assert len(from_system) > 10
    assert from_system == tokens(':root[data-theme="dark"]')


def _motion_blocks(css: str) -> tuple[str, str]:
    """El CSS dentro de `@media (prefers-reduced-motion: no-preference)` y el resto."""
    inside, outside, at = [], [], 0
    for match in re.finditer(r"@media \(prefers-reduced-motion: no-preference\) \{", css):
        outside.append(css[at : match.start()])
        depth, i = 1, match.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        inside.append(css[match.end() : i - 1])
        at = i
    outside.append(css[at:])
    return "".join(inside), "".join(outside)


def test_motion_only_runs_for_people_who_did_not_ask_to_reduce_it():
    moving, still = _motion_blocks((site_render.STATIC / "site.css").read_text())

    assert "@view-transition" in moving and "navigation: auto" in moving
    assert "eco-deposit" in moving and "eco-draw" in moving and "eco-grow" in moving
    motion = r"\banimation(-name)?:|@keyframes|@view-transition|view-transition-name"
    assert not re.search(motion, still)


def test_motion_starts_from_the_final_state_so_nothing_stays_hidden():
    moving, _ = _motion_blocks((site_render.STATIC / "site.css").read_text())

    # Las animaciones solo definen el punto de partida (`from`): el final es el estado normal.
    assert re.findall(r"@keyframes [\w-]+ \{\s*(\w+)", moving)
    assert set(re.findall(r"@keyframes [\w-]+ \{\s*(\w+)", moving)) <= {"from", "to"}
    assert "both" in moving


def test_the_current_section_is_marked_in_the_navigation(tmp_path):
    render_site([view()], tmp_path, years=(year(),), labels=LABELS)

    assert 'href="/en/" aria-current="page">Years' in year_page(tmp_path)
    assert 'aria-current="page"' not in page(tmp_path)


def test_a_partial_build_has_no_links_to_pages_it_did_not_write(tmp_path):
    render_site([view()], tmp_path)

    assert 'href="/en/"' not in page(tmp_path)


def domains(*shares) -> tuple[DomainShare, ...]:
    return tuple(
        DomainShare(slug=slug, downloads=int(share * 100), share=share, categories=())
        for slug, share in shares
    )


def test_the_home_page_draws_one_linked_column_per_year_with_a_segment_per_domain(tmp_path):
    views = (
        year(2023, domains=domains(("development", 0.75), ("data-ai", 0.25))),
        year(2024, domains=domains(("development", 0.5), ("data-ai", 0.5))),
    )

    render_years(tmp_path, *views)

    index = (tmp_path / "en" / "index.html").read_text()
    wide = index[index.index('class="strata wide"') :]
    wide = wide[: wide.index("</svg>")]
    assert wide.count("<rect") == 4
    assert wide.count('class="d-data-ai') == 2
    assert 'href="/en/year/2023/"' in wide and 'href="/en/year/2024/"' in wide


def test_the_strata_stack_the_featured_domain_at_the_base_in_any_input_order(tmp_path):
    render_years(tmp_path, year(2024, domains=domains(("infrastructure", 0.5), ("data-ai", 0.5))))

    index = (tmp_path / "en" / "index.html").read_text()
    wide = index[index.index('class="strata wide"') :]
    positions = dict(
        re.findall(r'class="d-([a-z-]+)" x="[^"]*" y="([\d.]+)"', wide[: wide.index("</svg>")])
    )

    assert float(positions["data-ai"]) > float(positions["infrastructure"])


def test_the_home_page_states_the_domain_that_gained_the_most_share(tmp_path):
    views = (
        year(2023, domains=domains(("development", 0.75), ("data-ai", 0.25))),
        year(2024, domains=domains(("development", 0.5), ("data-ai", 0.5))),
    )
    labels = {**LABELS, "data-ai": {"en": "Data & AI", "es": "Datos e IA"}}

    render_site([], tmp_path, years=views, labels=labels)

    english = (tmp_path / "en" / "index.html").read_text()
    spanish = (tmp_path / "es" / "index.html").read_text()
    assert (
        "Data &amp; AI went from 25.000% of catalog downloads in 2023 to 50.000% in 2024."
        in english
    )
    assert (
        "Datos e IA pasó de 25,000 % de las descargas del catálogo en 2023 a 50,000 % en 2024."
        in spanish
    )


def test_the_home_page_states_no_finding_when_no_domain_gained_share(tmp_path):
    same = domains(("development", 1.0))

    render_years(tmp_path, year(2023, domains=same), year(2024, domains=same))

    assert 'class="lead"' not in (tmp_path / "en" / "index.html").read_text()


def test_a_year_in_progress_is_marked_as_partial_on_the_home_page(tmp_path):
    views = (
        year(
            2026,
            status="ytd",
            period_end=date(2026, 11, 8),
            previous_start=date(2025, 1, 1),
            previous_end=date(2025, 11, 8),
        ),
    )

    render_years(tmp_path, *views)

    assert 'class="d-development partial"' in (tmp_path / "en" / "index.html").read_text()


def test_no_index_is_written_without_years(tmp_path):
    render_site([view()], tmp_path)

    assert not (tmp_path / "en" / "index.html").exists()


def test_external_project_names_are_escaped_on_year_pages(tmp_path):
    evil = Mover(
        project="<script>alert(1)</script>",
        category="web",
        share=0.1,
        share_change=1.0,
        rank=1,
        rank_change=None,
    )

    render_years(tmp_path, year(movers_up=(evil,)))

    english = year_page(tmp_path)
    assert "<script>alert" not in english
    assert "&lt;script&gt;alert" in english


@pytest.mark.parametrize("lang", ["en", "es"])
def test_year_pages_have_no_inline_script_or_style(tmp_path, lang):
    render_years(tmp_path)

    html = year_page(tmp_path, lang=lang)

    assert " style=" not in html
    scripts = re.findall(r"<script([^>]*)>(.*?)</script>", html, flags=re.S)
    assert all(
        'type="application/json"' in attrs or (' src="' in attrs and not body)
        for attrs, body in scripts
    )


def charts(out, number: int = 2024) -> dict[str, dict]:
    html = year_page(out, number)
    found = re.findall(
        r'<script id="(chart-[a-z]+)-data" type="application/json">(.*?)</script>', html, re.S
    )
    return {name: json.loads(body) for name, body in found}


def test_year_charts_are_typed_data_with_a_container_each(tmp_path):
    render_years(tmp_path, year(2023), year(2024))

    found = charts(tmp_path)

    assert set(found) == {"chart-shares", "chart-python", "chart-volume"}
    for name in found:
        assert f'id="{name}"' in year_page(tmp_path)
    assert found["chart-shares"]["format"] == "percent"
    assert found["chart-volume"]["format"] == "compact"


def test_the_share_chart_ranks_categories_with_their_labels(tmp_path):
    render_years(tmp_path)

    option = charts(tmp_path)["chart-shares"]["option"]

    assert option["yAxis"]["data"] == ["Web development", "Testing"]
    assert option["series"][0]["data"] == [75.0, 25.0]


def test_the_share_chart_stops_at_twelve_categories(tmp_path):
    many = tuple(CategoryShare(slug=f"c{i}", downloads=20 - i, share=0.05) for i in range(20))
    domain = DomainShare(slug="development", downloads=100, share=1.0, categories=many)

    render_years(tmp_path, year(domains=(domain,)))

    assert len(charts(tmp_path)["chart-shares"]["option"]["yAxis"]["data"]) == 12


def test_the_python_chart_skips_versions_under_one_percent(tmp_path):
    versions = (
        PythonVersionShare(version="3.12", downloads=995, share=0.995),
        PythonVersionShare(version="3.1", downloads=5, share=0.005),
    )

    render_years(tmp_path, year(python_versions=versions))

    assert charts(tmp_path)["chart-python"]["option"]["yAxis"]["data"] == ["3.12"]


def test_the_volume_chart_covers_all_years_and_flags_special_ones(tmp_path):
    jump = VolumeView(total=5, previous=2, growth=None, discontinuities=(date(2018, 7, 27),))
    views = (
        year(2018, volume=jump),
        year(2019),
        year(
            2026,
            status="ytd",
            period_end=date(2026, 11, 8),
            previous_start=date(2025, 1, 1),
            previous_end=date(2025, 11, 8),
        ),
    )

    render_years(tmp_path, *views)

    option = charts(tmp_path, 2019)["chart-volume"]["option"]
    assert option["xAxis"]["data"] == ["2018*", "2019", "2026 YTD"]
    assert option["series"][0]["data"][-1]["itemStyle"] == {"opacity": 0.55}


def test_categories_are_visually_nested_under_their_domain(tmp_path):
    render_years(tmp_path)

    assert year_page(tmp_path).count('<tr class="nested">') == 2


def test_year_table_shows_the_leading_python_version_of_every_year(tmp_path):
    render_years(tmp_path, year(2023), year(2024))

    assert year_page(tmp_path).count("<td>3.12</td>") >= 2


@pytest.mark.parametrize("lang", ["en", "es"])
def test_year_page_matches_its_snapshot(tmp_path, lang):
    render_years(tmp_path, year(2023), year(2024))
    snapshot = SNAPSHOTS / f"year-{lang}.html"

    if os.environ.get("UPDATE_SNAPSHOTS"):
        snapshot.write_text(unversioned(year_page(tmp_path, lang=lang)))

    assert unversioned(year_page(tmp_path, lang=lang)) == snapshot.read_text()


# Publicación: entrada, 404 y SEO


def render_all(out) -> None:
    render_site([view()], out, years=(year(),), labels=LABELS)


def test_the_root_redirects_to_the_english_home(tmp_path):
    render_all(tmp_path)

    rules = (tmp_path / "_redirects").read_text().splitlines()

    assert rules == ["/ /en/ 302"]


@pytest.mark.parametrize(
    ("location", "lang", "message"),
    [("404.html", "en", "Page not found"), ("es/404.html", "es", "Página no encontrada")],
)
def test_a_missing_page_answers_in_its_language_and_is_not_indexed(
    tmp_path, location, lang, message
):
    render_all(tmp_path)

    html = (tmp_path / location).read_text()

    assert f'<html lang="{lang}">' in html
    assert message in html
    assert '<meta name="robots" content="noindex">' in html
    assert f'href="/{lang}/"' in html
    assert 'rel="canonical"' not in html


SITE = "https://ecopy.pages.dev"


def test_every_page_declares_its_canonical_address_and_both_languages(tmp_path):
    render_all(tmp_path)
    pages = {
        "library/fastapi/": page(tmp_path, "es"),
        "year/2024/": year_page(tmp_path, lang="es"),
        "": (tmp_path / "es" / "index.html").read_text(),
    }

    for path, html in pages.items():
        head = html[: html.index("</head>")]
        assert f'<link rel="canonical" href="{SITE}/es/{path}">' in head
        assert f'<link rel="alternate" hreflang="en" href="{SITE}/en/{path}">' in head
        assert f'<link rel="alternate" hreflang="es" href="{SITE}/es/{path}">' in head
        assert f'<link rel="alternate" hreflang="x-default" href="{SITE}/en/{path}">' in head


def description(html: str) -> str:
    return re.search(r'<meta name="description" content="([^"]*)">', html).group(1)


def test_each_page_describes_itself_for_search_results(tmp_path):
    render_all(tmp_path)

    home = description((tmp_path / "en" / "index.html").read_text())
    library = description(page(tmp_path, "es"))
    year_text = description(year_page(tmp_path))

    assert "Python" in home
    assert "fastapi" in library and "descargas" in library
    assert "2024" in year_text
    assert len({home, library, year_text}) == 3


def test_the_description_escapes_external_project_names(tmp_path):
    render_site([view('x"><script>')], tmp_path)

    html = page(tmp_path, project=site_render._slug('x"><script>'))

    assert '"><script>' not in html[: html.index("</head>")]


def test_every_page_links_the_favicon_served_by_the_site(tmp_path):
    render_all(tmp_path)

    icon = r'<link rel="icon" href="/static/favicon\.svg\?v=[0-9a-f]{12}" type="image/svg\+xml">'
    assert re.search(icon, page(tmp_path))
    assert (tmp_path / "static" / "favicon.svg").read_text().startswith("<svg")


def sitemap_urls(out) -> list[str]:
    return re.findall(r"<loc>([^<]+)</loc>", (out / "sitemap.xml").read_text())


def test_the_sitemap_lists_every_page_in_both_languages_and_no_error_page(tmp_path):
    render_all(tmp_path)

    urls = sitemap_urls(tmp_path)

    for lang in ("en", "es"):
        assert f"{SITE}/{lang}/" in urls
        assert f"{SITE}/{lang}/library/fastapi/" in urls
        assert f"{SITE}/{lang}/year/2024/" in urls
    assert not any("404" in url for url in urls)
    assert f"{SITE}/{lang}/methodology/" in urls
    assert len(urls) == len(set(urls)) == 8


def test_the_sitemap_escapes_what_it_lists(tmp_path):
    render_site([view("a&b")], tmp_path)

    xml = (tmp_path / "sitemap.xml").read_text()

    assert "a&b" not in xml


def test_robots_allow_crawling_and_point_to_the_sitemap(tmp_path):
    render_all(tmp_path)

    robots = (tmp_path / "robots.txt").read_text().splitlines()

    assert robots == ["User-agent: *", "Allow: /", f"Sitemap: {SITE}/sitemap.xml"]


# Metodología


def methodology(out, lang: str = "en") -> str:
    return (out / lang / "methodology" / "index.html").read_text()


def test_the_methodology_page_exists_in_both_languages_and_is_listed(tmp_path):
    render_all(tmp_path)

    assert "<h1>Methodology</h1>" in methodology(tmp_path, "en")
    assert "<h1>Metodología</h1>" in methodology(tmp_path, "es")
    assert f"{SITE}/es/methodology/" in sitemap_urls(tmp_path)


def test_the_methodology_states_the_data_calendar_the_code_uses(tmp_path):
    from ecopy.metrics import METHODOLOGY_VERSION
    from ecopy.quality import DEGRADED_DAYS, DISCONTINUITIES, GAPS, SOURCE_START

    render_all(tmp_path)
    html = methodology(tmp_path, "es")

    assert SOURCE_START.isoformat() in html
    assert f"Versión metodológica vigente: {METHODOLOGY_VERSION}" in html
    for day in DISCONTINUITIES:
        assert f'<time datetime="{day}">{day}</time>' in html
    for first, last in (*GAPS, *DEGRADED_DAYS):
        assert f'<time datetime="{first}">{first}</time>' in html
        if last != first:
            assert f'<time datetime="{last}">{last}</time>' in html


def test_every_discontinuity_is_explained_in_both_languages(tmp_path):
    from ecopy.quality import DISCONTINUITIES

    render_all(tmp_path)

    for lang in ("en", "es"):
        html = methodology(tmp_path, lang)
        for day in DISCONTINUITIES:
            assert re.search(rf'<li><time datetime="{day}">{day}</time>: \S', html), (lang, day)


def test_the_methodology_explains_pypis_2026_counting_change_with_its_source(tmp_path):
    render_all(tmp_path)

    english, spanish = methodology(tmp_path, "en"), methodology(tmp_path, "es")
    source = f'<a href="https://blog.pypi.org/posts/2026-08-31-download-counts/" {EXTERNAL}>'

    assert source in english and source in spanish
    assert ".metadata" in english and ".metadata" in spanish
    assert "Cause unknown" not in english and "Causa desconocida" not in spanish
    assert "not fully comparable" in english and "no son del todo comparables" in spanish


def test_the_methodology_explains_the_provisional_close(tmp_path):
    render_all(tmp_path)

    assert "provisional close" in methodology(tmp_path, "en")
    assert "cierre provisional" in methodology(tmp_path, "es")


def test_every_page_links_the_methodology_from_its_footer(tmp_path):
    render_all(tmp_path)

    for html in (page(tmp_path, "es"), year_page(tmp_path, lang="es"), methodology(tmp_path, "es")):
        footer = html[html.index('<footer class="site">') :]
        assert '<a href="/es/methodology/">Metodología</a>' in footer


def test_the_methodology_version_on_a_year_page_links_to_its_explanation(tmp_path):
    render_all(tmp_path)

    assert '<a href="/en/methodology/">Methodology version 1</a>' in year_page(tmp_path)


# Accesibilidad


def test_every_page_starts_with_a_link_that_skips_to_the_content(tmp_path):
    render_all(tmp_path)

    for lang, text in (("en", "Skip to content"), ("es", "Saltar al contenido")):
        html = page(tmp_path, lang)
        body = html[html.index("<body>") + len("<body>") :].lstrip()
        assert body.startswith(f'<a class="skip" href="#main">{text}</a>')
        assert '<main id="main"' in html


def test_the_mark_is_the_name_with_the_snake_as_its_hyphen(tmp_path):
    render_all(tmp_path)

    html = page(tmp_path)
    mark = re.search(r'<a class="mark" href="/en/"[^>]*>.*?</a>', html, re.S)[0]

    assert 'aria-label="eco-py"' in mark
    assert re.search(r'eco</span><svg class="snake"[^>]*aria-hidden="true"', mark)
    assert mark.endswith("py</span></a>")
    assert "style=" not in mark and "<style" not in mark
    assert "<title>fastapi · eco-py</title>" in html


def test_the_favicon_is_the_snake_and_carries_no_style_of_its_own(tmp_path):
    render_all(tmp_path)

    icon = (tmp_path / "static" / "favicon.svg").read_text()

    assert "<circle" in icon and "<path" in icon
    assert "style" not in icon and "<script" not in icon and "href" not in icon


def test_no_page_shows_the_name_without_its_hyphen(tmp_path):
    render_all(tmp_path)

    for path in tmp_path.rglob("*.html"):
        text = re.sub(r"<[^>]+>", " ", path.read_text())
        assert not re.search(r"(?<![/.\w-])ecopy(?![.\w/-])", text), path


def test_the_methodology_explains_where_a_trimmed_series_starts(tmp_path):
    render_all(tmp_path)

    english, spanish = methodology(tmp_path, "en"), methodology(tmp_path, "es")

    assert "first release still on PyPI" in english and "100 downloads" in english
    assert "primera versión que sigue en PyPI" in spanish and "100 descargas" in spanish


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from strings(item)


def test_no_text_of_the_site_says_the_name_without_its_hyphen():
    texts = [*strings(i18n.TEXTS), *strings(methodology_texts.TEXTS)]

    assert len(texts) > 100
    assert [text for text in texts if re.search(r"(?<![/.\w-])ecopy(?![.\w/-])", text)] == []
