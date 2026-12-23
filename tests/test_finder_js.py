"""Orden de las sugerencias del buscador de /library/ (finder.js), corrido con node."""

import json
import shutil
import subprocess

import pytest

from ecopy.site.render import STATIC

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="hace falta node")


def rank(keys: list[str], query: str, limit: int | None = None) -> list[str]:
    script = (
        f"const {{ rank }} = require({json.dumps(str(STATIC / 'finder.js'))});"
        "const [keys, query, limit] = JSON.parse(process.argv[1]);"
        "const entries = keys.map((key) => ({ key }));"
        "const found = limit === null ? rank(entries, query) : rank(entries, query, limit);"
        "process.stdout.write(JSON.stringify(found.map((e) => e.key)));"
    )
    out = subprocess.run(
        [NODE, "-e", script, json.dumps([keys, query, limit])],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


def test_exact_match_first_then_names_that_start_with_it_then_the_rest_in_page_order():
    keys = ["types-requests", "requests-oauthlib", "requests", "httpx", "requests-toolbelt"]

    assert rank(keys, "requests") == [
        "requests",
        "requests-oauthlib",
        "requests-toolbelt",
        "types-requests",
    ]


def test_dashes_underscores_dots_spaces_and_case_do_not_matter():
    keys = ["flask-sqlalchemy", "sqlalchemy", "zope-interface"]

    assert rank(keys, "Flask_SQL") == ["flask-sqlalchemy"]
    assert rank(keys, "zope.inter") == ["zope-interface"]
    assert rank(keys, "  flask  sql ") == ["flask-sqlalchemy"]


def test_an_empty_query_suggests_nothing():
    assert rank(["six", "rich"], "") == []
    assert rank(["six", "rich"], " - ") == []


def test_at_most_eight_suggestions_by_default():
    keys = [f"py-{i}" for i in range(20)]

    assert rank(keys, "py") == keys[:8]
    assert rank(keys, "py", 3) == keys[:3]


def test_no_match_gives_an_empty_list():
    assert rank(["six", "rich"], "presidio") == []
