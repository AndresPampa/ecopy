"""Links que salen de ecopy: pestaña nueva, sin `opener` ni referer y con aviso accesible.

Regla (pedido del usuario, 2026-12-04): todo link a otro sitio abre en una pestaña nueva;
los internos (`/…`, `#…`, `?…`) siguen en la misma pestaña.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from tests.test_cli_discover import built, saved_list

TEMPLATES = Path(__file__).parents[1] / "src/ecopy/site/templates"
INTERNAL = ("/", "#", "?")
NEW_TAB = {"en": "opens in a new tab", "es": "se abre en una pestaña nueva"}


class Anchors(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str | None]] = []
        self.ids: dict[str, dict[str, str | None]] = {}
        self._open: str | None = None
        self.texts: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a":
            self.links.append(attributes)
        if attributes.get("id"):
            self.ids[attributes["id"]] = attributes
            self._open = attributes["id"]
            self.texts[self._open] = ""

    def handle_endtag(self, tag):
        self._open = None

    def handle_data(self, data):
        if self._open:
            self.texts[self._open] += data


def parse(html: str) -> Anchors:
    parser = Anchors()
    parser.feed(html)
    return parser


def is_external(href: str) -> bool:
    return not href.startswith(INTERNAL)


def test_every_external_link_in_the_templates_opens_in_a_new_tab_and_internal_ones_do_not():
    tags = re.compile(r"<a\s[^>]*>")
    checked = 0
    for template in sorted(TEMPLATES.glob("*.html")):
        for tag in tags.findall(template.read_text()):
            href = re.search(r'href="([^"]*)"', tag)
            assert href, (template.name, tag)
            if is_external(href.group(1)):
                checked += 1
                assert 'target="_blank"' in tag, (template.name, tag)
                assert 'aria-describedby="new-tab"' in tag, (template.name, tag)
            else:
                assert "target=" not in tag, (template.name, tag)
    assert checked >= 15  # hoy son 15: si baja de golpe, la expresión dejó de encontrarlos


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    tmp_path = tmp_path_factory.mktemp("site")
    saved_list(tmp_path)
    code, out = built(tmp_path)
    assert code == 0
    return out


def pages(out: Path):
    for page in sorted(out.rglob("*.html")):
        yield page, page.relative_to(out).parts[0], parse(page.read_text())


def test_every_external_link_of_the_built_site_opens_safely_in_a_new_tab(site):
    external = 0
    for page, _, parsed in pages(site):
        for link in parsed.links:
            href = link.get("href") or ""
            if not is_external(href):
                assert "target" not in link, (page, link)
                continue
            external += 1
            rel = (link.get("rel") or "").split()
            assert link.get("target") == "_blank", (page, link)
            assert {"noopener", "noreferrer"} <= set(rel), (page, link)
            assert link.get("aria-describedby") == "new-tab", (page, link)
    assert external > 0


def test_the_kinds_of_external_link_keep_their_own_rel(site):
    discover = parse((site / "en/discover/index.html").read_text())
    repo = next(link for link in discover.links if link.get("href") == "https://github.com/o1/r1")
    assert set(repo["rel"].split()) == {"nofollow", "ugc", "noopener", "noreferrer"}

    footer = parse((site / "en/index.html").read_text())
    profile = next(
        link for link in footer.links if link.get("href") == "https://github.com/AndresPampa"
    )
    assert set(profile["rel"].split()) == {"me", "noopener", "noreferrer"}


def test_every_page_carries_the_hidden_new_tab_notice_in_its_language(site):
    seen = set()
    for page, lang, parsed in pages(site):
        if lang not in NEW_TAB:
            continue
        seen.add(lang)
        notice = parsed.ids.get("new-tab")
        assert notice is not None and "hidden" in notice, page
        assert parsed.texts["new-tab"] == NEW_TAB[lang], page
    assert seen == {"en", "es"}
