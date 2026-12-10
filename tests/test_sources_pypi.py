"""Adaptador de PyPI: primera subida, versiones recientes (RSS) y estado de cada versión."""

import pyexpat
import time
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pytest

from ecopy.models import FeedEntry
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.sources.pypi import USER_AGENT, ProjectNotFound, PyPI


def client(answers: dict):
    def handler(request: httpx.Request) -> httpx.Response:
        body = answers[request.url.path]
        return body if isinstance(body, httpx.Response) else httpx.Response(200, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def files(*times: str) -> list[dict]:
    return [{"upload_time_iso_8601": time} for time in times]


OPENAI = {
    "releases": {
        "0.1.0": files("2020-06-13T03:16:42.123456Z"),
        "0.0.2": files("2020-02-18T19:41:36.000000Z", "2020-02-18T19:41:40.000000Z"),
        "9.9.9": [],
    }
}


def test_the_first_upload_is_the_oldest_file_still_published():
    pypi = PyPI(client({"/pypi/openai/json": OPENAI}))

    assert pypi.first_upload("openai") == date(2020, 2, 18)


def test_the_day_is_taken_in_utc():
    late = {"releases": {"1": files("2020-02-18T23:30:00.000000-05:00")}}

    assert PyPI(client({"/pypi/x/json": late})).first_upload("x") == date(2020, 2, 19)


def test_a_project_without_files_or_unknown_to_pypi_has_no_first_upload():
    answers = {"/pypi/empty/json": {"releases": {"1": []}}, "/pypi/gone/json": httpx.Response(404)}
    pypi = PyPI(client(answers))

    assert pypi.first_upload("empty") is None
    assert pypi.first_upload("gone") is None


@pytest.mark.parametrize(
    "body",
    [
        httpx.Response(503),
        httpx.Response(500, json={"releases": {}}),
        httpx.Response(200, text="<html>"),
        {"info": {}},
        {"releases": {"1": [{"upload_time_iso_8601": "ayer"}]}},
        {"releases": {"1": [{}]}},
        {"releases": []},
    ],
)
def test_an_error_or_an_unexpected_body_is_a_source_error(body):
    with pytest.raises(SourceError):
        PyPI(client({"/pypi/x/json": body})).first_upload("x")


# --- Etapa 8c: versiones recientes (RSS por proyecto) y estado de cada versión ---------------

FEED = (Path(__file__).parent / "fixtures" / "pypi" / "sqlparse_releases.xml").read_bytes()


def recording(handler):
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    return httpx.Client(transport=httpx.MockTransport(record)), seen


def feed_client(body: bytes | httpx.Response):
    def handler(request: httpx.Request) -> httpx.Response:
        return body if isinstance(body, httpx.Response) else httpx.Response(200, content=body)

    return recording(handler)


def rss(*items: str) -> bytes:
    inner = "".join(f"<item>{item}</item>" for item in items)
    return f'<?xml version="1.0"?><rss version="2.0"><channel>{inner}</channel></rss>'.encode()


def test_the_feed_gives_version_and_utc_upload_time_of_each_item():
    http, seen = feed_client(FEED)

    entries = PyPI(http).releases_feed("sqlparse")

    assert entries == (
        FeedEntry("0.6.1", datetime(2026, 11, 1, 18, 6, 45, tzinfo=UTC)),
        FeedEntry("0.6.0", datetime(2026, 8, 13, 19, 16, 4, tzinfo=UTC)),
        FeedEntry("0.5.5", datetime(2025, 12, 19, 7, 17, 45, tzinfo=UTC)),
    )
    assert all(entry.uploaded_at.utcoffset().total_seconds() == 0 for entry in entries)
    assert str(seen[0].url) == "https://pypi.org/rss/project/sqlparse/releases.xml"
    assert seen[0].headers["user-agent"] == USER_AGENT


def test_the_user_agent_identifies_the_project():
    assert USER_AGENT == "ecopy (+https://github.com/AndresPampa/ecopy)"


def test_the_author_email_of_the_feed_is_never_returned():
    assert b"user@example.com" in FEED
    entries = PyPI(feed_client(FEED)[0]).releases_feed("sqlparse")

    assert "example.com" not in repr(entries)


def test_a_version_repeated_in_the_feed_keeps_the_oldest_date():
    body = rss(
        "<title>1.0</title><pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate>",
        "<title>1.0</title><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate>",
    )

    entries = PyPI(feed_client(body)[0]).releases_feed("x")

    assert entries == (FeedEntry("1.0", datetime(2026, 12, 7, 10, tzinfo=UTC)),)


def test_an_invalid_version_title_is_dropped_and_counted():
    body = rss(
        "<title>&lt;script&gt;</title><pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate>",
        "<title>2.0</title><pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate>",
    )
    pypi = PyPI(feed_client(body)[0])

    assert [entry.version for entry in pypi.releases_feed("x")] == ["2.0"]
    assert pypi.invalid_versions == 1


def test_names_with_odd_characters_are_quoted_in_the_url():
    http, seen = feed_client(rss())
    PyPI(http).releases_feed("a/../b c")

    assert seen[0].url.raw_path == b"/rss/project/a%2F..%2Fb%20c/releases.xml"


def test_an_unknown_project_is_project_not_found_and_a_source_error():
    with pytest.raises(ProjectNotFound):
        PyPI(feed_client(httpx.Response(404))[0]).releases_feed("x")
    assert issubclass(ProjectNotFound, SourceError)


def test_another_status_or_a_network_error_is_a_source_error():
    with pytest.raises(SourceError) as error:
        PyPI(feed_client(httpx.Response(500))[0]).releases_feed("x")
    assert not isinstance(error.value, (ProjectNotFound, MalformedResponse))

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sin red")

    with pytest.raises(SourceError):
        PyPI(recording(broken)[0]).releases_feed("x")


@pytest.mark.parametrize(
    "body",
    [
        b"<rss><channel><item>",
        rss("<pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate>"),
        rss("<title>1.0</title>"),
        rss("<title>1.0</title><pubDate>ayer</pubDate>"),
        rss("<title>1.0</title><pubDate>Tue, 08 Dec 2026 10:00:00 +0300</pubDate>"),
        rss("<title>1.0</title><pubDate>Tue, 08 Dec 2026 10:00:00</pubDate>"),
        b"<html>no es un feed</html>",
    ],
)
def test_a_broken_feed_is_a_malformed_response(body):
    with pytest.raises(MalformedResponse):
        PyPI(feed_client(body)[0]).releases_feed("x")


LAUGHS = b"""<?xml version="1.0"?>
<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
<!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
<!ENTITY lol4 "&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;">
<!ENTITY lol5 "&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;">
<!ENTITY lol6 "&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;">
<!ENTITY lol7 "&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;">
<!ENTITY lol8 "&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;">
<!ENTITY lol9 "&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;">]>
<rss><channel><item><title>&lol9;</title></item></channel></rss>"""

EXTERNAL = b"""<?xml version="1.0"?>
<!DOCTYPE r [<!ENTITY x SYSTEM "file:///etc/passwd">]>
<rss><channel><item><title>&x;</title></item></channel></rss>"""


HARMLESS_DOCTYPE = (
    b'<?xml version="1.0"?><!DOCTYPE rss><rss version="2.0"><channel><item><title>1.0</title>'
    b"<pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"
)


@pytest.mark.parametrize("body", [LAUGHS, EXTERNAL, HARMLESS_DOCTYPE])
def test_a_doctype_is_rejected_before_parsing(body):
    started = time.monotonic()
    with pytest.raises(MalformedResponse):
        PyPI(feed_client(body)[0]).releases_feed("x")
    assert time.monotonic() - started < 1


def test_the_python_in_use_has_an_expat_that_limits_entity_expansion():
    assert pyexpat.version_info >= (2, 4, 1)


def streaming(chunks, limit_hint: int):
    """Un cuerpo que falla si alguien lo lee mucho más allá del tope."""

    class Body(httpx.SyncByteStream):
        def __iter__(self):
            read = 0
            for chunk in chunks:
                read += len(chunk)
                assert read <= limit_hint + len(chunk), "se siguió leyendo después del tope"
                yield chunk

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=Body())

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_a_feed_over_one_megabyte_is_cut_while_streaming():
    endless = (b"x" * 65536 for _ in range(10_000))
    with pytest.raises(MalformedResponse):
        PyPI(streaming(endless, 1_000_000)).releases_feed("x")


def test_a_version_json_over_five_megabytes_is_cut_while_streaming():
    endless = (b"x" * 65536 for _ in range(10_000))
    with pytest.raises(MalformedResponse):
        PyPI(streaming(endless, 5_000_000)).version_status("x", "1.0")


def json_client(body):
    def handler(request: httpx.Request) -> httpx.Response:
        return body if isinstance(body, httpx.Response) else httpx.Response(200, json=body)

    return recording(handler)


@pytest.mark.parametrize(("yanked", "status"), [(True, "yanked"), (False, "available")])
def test_the_version_status_reads_only_yanked(yanked, status):
    body = {"info": {"yanked": yanked, "author_email": "user@example.com"}}
    http, seen = json_client(body)

    assert PyPI(http).version_status("sqlparse", "0.6.1") == status
    assert str(seen[0].url) == "https://pypi.org/pypi/sqlparse/0.6.1/json"
    assert seen[0].headers["user-agent"] == USER_AGENT


def test_a_deleted_version_is_removed_not_an_error():
    assert PyPI(json_client(httpx.Response(404))[0]).version_status("x", "1.0") == "removed"


def test_the_version_is_quoted_in_the_status_url():
    http, seen = json_client({"info": {"yanked": False}})
    PyPI(http).version_status("x", "1.0+local/..")

    assert seen[0].url.raw_path == b"/pypi/x/1.0%2Blocal%2F../json"


@pytest.mark.parametrize(
    "body",
    [
        {"info": {"yanked": "true"}},
        {"info": {"yanked": 1}},
        {"info": {}},
        {"releases": {}},
        [],
        httpx.Response(200, text="<html>"),
    ],
)
def test_an_unexpected_status_body_is_a_malformed_response(body):
    with pytest.raises(MalformedResponse):
        PyPI(json_client(body)[0]).version_status("x", "1.0")


def test_a_failing_status_request_is_a_source_error():
    with pytest.raises(SourceError):
        PyPI(json_client(httpx.Response(503))[0]).version_status("x", "1.0")
