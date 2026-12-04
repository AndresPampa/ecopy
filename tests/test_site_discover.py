"""Sitio de Descubrir (8b): /discover/, el bloque de la portada, la navegación y su seguridad."""

import os
import re
from datetime import date

import pytest

from ecopy.models import DiscoverRow, DiscoverView
from ecopy.site import render_site
from tests.test_site import SNAPSHOTS, unversioned
from tests.test_site_browse import LABELS, browse, view, year

REL = 'rel="nofollow ugc noopener noreferrer"'


def row(rank: int = 1, **changes) -> DiscoverRow:
    values = {
        "rank": rank,
        "full_name": f"owner{rank}/repo{rank}",
        "url": f"https://github.com/owner{rank}/repo{rank}",
        "description": "Debloat any TV over Wi-Fi.",
        "stars": 62_784 - rank,
        "age_days": 47,
        "license": "MIT",
        "topics": ("adb", "debloat"),
        "in_catalog": False,
    }
    return DiscoverRow(**{**values, **changes})


def discover(*rows: DiscoverRow, stale: bool = False) -> DiscoverView:
    return DiscoverView(
        captured_on=date(2026, 12, 3),
        age_days=10 if stale else 0,
        stale=stale,
        rows=rows or tuple(row(i) for i in range(1, 8)),
    )


def build(out, found: DiscoverView | None = None) -> None:
    data = browse()
    data = data.model_copy(update={"discover": found})
    render_site([view()], out, years=(year(),), labels=LABELS, browse=data)


def read(out, path: str = "discover", lang: str = "en") -> str:
    return (out / lang / path / "index.html").read_text()


def test_the_discover_page_lists_each_repo_with_its_figures(tmp_path):
    build(tmp_path, discover())

    html = read(tmp_path)

    assert "owner1/repo1" in html and "62,783" in html
    assert "Debloat any TV over Wi-Fi." in html
    assert "47 days" in html and "MIT" in html and "adb" in html
    assert "not a recommendation" in html


def test_external_links_pass_no_reputation(tmp_path):
    build(tmp_path, discover())

    html = read(tmp_path) + read(tmp_path, "")
    links = re.findall(r'<a [^>]*href="https://github.com/owner[^"]*"[^>]*>', html)

    assert links
    assert all(REL in link for link in links)


def test_text_from_github_is_escaped_and_not_translated(tmp_path):
    hostile = row(1, description="<script>alert(1)</script>", topics=("x",))
    build(tmp_path, discover(hostile))

    html = read(tmp_path)

    assert "<script>alert(1)" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert 'translate="no"' in html


@pytest.mark.parametrize(
    ("license_", "label"),
    [("NOASSERTION", "other / unidentified"), (None, "no license"), ("MIT", "MIT")],
)
def test_the_license_column_names_unusual_cases(tmp_path, license_, label):
    build(tmp_path, discover(row(1, license=license_)))

    assert label in read(tmp_path)


def test_the_catalog_mark_is_shown(tmp_path):
    build(tmp_path, discover(row(1, in_catalog=True), row(2)))

    assert read(tmp_path).count("in the catalog") == 1


def test_without_a_list_there_is_no_page_nav_entry_or_home_block(tmp_path):
    build(tmp_path, None)

    assert not (tmp_path / "en/discover").exists()
    assert 'href="/en/discover/"' not in read(tmp_path, "library")
    assert "owner1/repo1" not in read(tmp_path, "")


def test_with_a_list_the_nav_reaches_the_page_and_marks_it(tmp_path):
    build(tmp_path, discover())

    assert 'href="/en/discover/"' in read(tmp_path, "library")
    assert 'href="/en/discover/" aria-current="page">Discover' in read(tmp_path)
    assert 'href="/es/discover/" aria-current="page">Descubrir' in read(tmp_path, lang="es")


def test_the_home_page_shows_the_first_five_and_links_to_the_rest(tmp_path):
    build(tmp_path, discover())

    home = read(tmp_path, "")

    assert all(f"owner{i}/repo{i}" in home for i in range(1, 6))
    assert "owner6/repo6" not in home
    assert 'href="/en/discover/"' in home


def test_a_stale_list_is_hidden_from_the_home_page_and_flagged_on_its_page(tmp_path):
    build(tmp_path, discover(stale=True))

    assert "owner1/repo1" not in read(tmp_path, "")
    page = read(tmp_path)
    assert "owner1/repo1" in page
    assert 'class="stale"' in page


def test_a_fresh_list_has_no_stale_notice(tmp_path):
    build(tmp_path, discover())

    assert 'class="stale"' not in read(tmp_path)


def test_the_methodology_explains_discover_and_how_to_ask_for_removal(tmp_path):
    build(tmp_path, discover())

    for lang, word in (("en", "Removal request template"), ("es", "plantilla Pedido de retiro")):
        html = read(tmp_path, "methodology", lang)
        assert word in html and "AndresPampa/ecopy" in html


def test_the_page_is_in_the_sitemap(tmp_path):
    build(tmp_path, discover())

    assert "/en/discover/" in (tmp_path / "sitemap.xml").read_text()


@pytest.mark.parametrize("lang", ["en", "es"])
def test_discover_page_matches_its_snapshot(tmp_path, lang):
    build(
        tmp_path,
        discover(
            row(1, in_catalog=True),
            row(2, license="NOASSERTION"),
            row(3, license=None, description=None, topics=()),
        ),
    )
    snapshot = SNAPSHOTS / f"discover-{lang}.html"
    html = unversioned(read(tmp_path, lang=lang))

    if os.environ.get("UPDATE_SNAPSHOTS"):
        snapshot.write_text(html)

    assert html == snapshot.read_text()


def test_the_removal_template_labels_its_issues():
    from pathlib import Path

    import yaml

    path = Path(__file__).parent.parent / ".github/ISSUE_TEMPLATE/retiro.yml"
    template = yaml.safe_load(path.read_text())

    assert template["labels"] == ["retiro"]
    assert template["body"][1]["validations"]["required"] is True
