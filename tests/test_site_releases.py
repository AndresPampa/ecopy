"""Sitio de la Etapa 8c: /releases/, el bloque de la portada y la última versión en la ficha."""

import os
import re
from datetime import date

import pytest

from ecopy.models import LatestRelease, RecentReleases, ReleaseDay, ReleaseItem
from ecopy.site import render_site
from tests.test_site import EXTERNAL, SNAPSHOTS, unversioned
from tests.test_site_browse import LABELS, browse, view, year


def item(project="fastapi", version="0.121.0", day=9, kind="minor") -> ReleaseItem:
    return ReleaseItem(
        project=project,
        version=version,
        uploaded_on=date(2026, 12, day),
        kind=kind,
        category="web",
        url=f"https://pypi.org/project/{project}/{version}/",
    )


ITEMS = (
    item(),
    item("pytest", "9.0.0", 9, "major"),
    item("black", "26.12.0", 7, "date"),
    item("uvicorn", "0.40.1", 7, "patch"),
    item("legacy", "1.0", 7, "unknown"),
)


def recent(*items: ReleaseItem, stale=False, latest=None) -> RecentReleases:
    items = items or ITEMS
    days = sorted({i.uploaded_on for i in items}, reverse=True)
    return RecentReleases(
        since=date(2026, 12, 4),
        until=date(2026, 12, 10),
        age_days=4 if stale else 0,
        stale=stale,
        days=tuple(
            ReleaseDay(day=d, rows=tuple(i for i in items if i.uploaded_on == d)) for d in days
        ),
        top=tuple(i for i in items if i.kind in ("major", "minor")),
        latest=latest
        if latest is not None
        else {"fastapi": LatestRelease(stable=item(), pre=item(version="0.122.0rc1", day=10))},
    )


def build(out, found: RecentReleases | None) -> None:
    data = browse().model_copy(update={"recent": found})
    render_site([view()], out, years=(year(),), labels=LABELS, browse=data)


def read(out, path="releases", lang="en") -> str:
    return (out / lang / path / "index.html").read_text()


def test_the_page_lists_versions_by_day_with_kind_category_and_pypi_link(tmp_path):
    build(tmp_path, recent())

    html = read(tmp_path)

    assert html.index("Dec 9, 2026") < html.index("Dec 7, 2026")
    assert 'href="/en/library/fastapi/"' in html
    assert "0.121.0" in html and "minor" in html and "major" in html and "patch" in html
    assert "by date" in html
    assert re.search(r"<td[^>]*>—</td>", html)
    assert "Web" in html
    assert f'href="https://pypi.org/project/fastapi/0.121.0/" {EXTERNAL}' in html
    assert "Dec 4, 2026" in html and "Dec 10, 2026" in html


def test_spanish_labels_and_dates(tmp_path):
    build(tmp_path, recent())

    html = read(tmp_path, lang="es")

    assert "9 dic 2026" in html and "menor" in html and "por fecha" in html


def test_a_version_with_markup_is_escaped(tmp_path):
    build(tmp_path, recent(item(version="<b>1</b>")))

    html = read(tmp_path) + read(tmp_path, "")

    assert "<b>1</b>" not in html
    assert "&lt;b&gt;1&lt;/b&gt;" in html


def test_without_runs_there_is_no_page_home_block_or_library_line(tmp_path):
    build(tmp_path, None)

    assert not (tmp_path / "en/releases").exists()
    assert "/en/releases/" not in read(tmp_path, "")
    assert "Latest version" not in read(tmp_path, "library/fastapi")


def test_the_page_is_in_the_sitemap_but_not_in_the_navigation(tmp_path):
    build(tmp_path, recent())

    assert "/en/releases/" in (tmp_path / "sitemap.xml").read_text()
    nav = re.search(r"<nav.*?</nav>", read(tmp_path, "library"), re.S).group(0)
    assert "/en/releases/" not in nav


def test_the_home_block_shows_the_top_and_links_to_all(tmp_path):
    build(tmp_path, recent())

    home = read(tmp_path, "")
    block = re.search(r'<section class="releases-home">.*?</section>', home, re.S).group(0)

    assert 'href="/en/library/pytest/"' in block and "9.0.0" in block
    assert "black" not in block
    assert 'href="/en/releases/"' in block


def test_a_stale_list_is_hidden_from_home_and_flagged_on_its_page(tmp_path):
    build(tmp_path, recent(stale=True))

    assert "releases-home" not in read(tmp_path, "")
    assert 'class="stale"' in read(tmp_path)


def test_a_fresh_list_has_no_stale_notice(tmp_path):
    build(tmp_path, recent())

    assert 'class="stale"' not in read(tmp_path)


def test_an_empty_window_says_so_and_has_no_home_block(tmp_path):
    empty = RecentReleases(
        since=date(2026, 12, 4),
        until=date(2026, 12, 10),
        age_days=0,
        stale=False,
        days=(),
        top=(),
        latest={},
    )
    build(tmp_path, empty)

    assert "No stable versions" in read(tmp_path)
    assert "releases-home" not in read(tmp_path, "")


def test_the_library_page_shows_the_latest_version_and_a_folded_prerelease(tmp_path):
    build(tmp_path, recent())

    html = read(tmp_path, "library/fastapi")

    assert "Latest version" in html
    assert f'href="https://pypi.org/project/fastapi/0.121.0/" {EXTERNAL}' in html
    assert re.search(r"<details[^>]*>\s*<summary>Pre-release</summary>.*0\.122\.0rc1", html, re.S)


def test_a_library_without_versions_has_no_line(tmp_path):
    build(tmp_path, recent(latest={}))

    assert "Latest version" not in read(tmp_path, "library/fastapi")


def test_the_methodology_explains_releases(tmp_path):
    build(tmp_path, recent())

    for lang, words in (
        ("en", ("RSS", "yanked", "7 days")),
        ("es", ("RSS", "retiradas", "7 días")),
    ):
        html = read(tmp_path, "methodology", lang)
        assert all(word in html for word in words)


@pytest.mark.parametrize("lang", ["en", "es"])
def test_releases_page_matches_its_snapshot(tmp_path, lang):
    build(tmp_path, recent())
    html = unversioned(read(tmp_path, lang=lang))
    home = re.search(
        r'<section class="releases-home">.*?</section>', read(tmp_path, "", lang), re.S
    )
    library = re.search(
        r'<div class="latest-release">.*?</div>\s*(<details.*?</details>)?',
        read(tmp_path, "library/fastapi", lang),
        re.S,
    )
    parts = {
        f"releases-{lang}.html": html,
        f"releases-home-{lang}.html": home.group(0) + "\n",
        f"releases-library-{lang}.html": library.group(0) + "\n",
    }
    for name, text in parts.items():
        snapshot = SNAPSHOTS / name
        if os.environ.get("UPDATE_SNAPSHOTS"):
            snapshot.write_text(text)
        assert text == snapshot.read_text()
