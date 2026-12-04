"""Adaptador de GitHub: historia de estrellas con paginación, cuadre y límites de la API."""

import json
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pytest

from ecopy.models import RepoCandidate
from ecopy.sources.clickpy import MalformedResponse, SourceError
from ecopy.sources.github import BudgetExhausted, GitHub, RateLimited

WEEK_1 = int(datetime(2024, 1, 7, tzinfo=UTC).timestamp())
WEEK_2 = int(datetime(2024, 1, 14, tzinfo=UTC).timestamp())


def week(when: int, total: int) -> dict:
    return {"week": when, "total": total, "days": [total, 0, 0, 0, 0, 0, 0]}


def answer(routes: dict, headers: dict | None = None):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        key = request.url.path
        if key.endswith("/history"):
            key = f"{key}?{request.url.params['page']}"
        body = routes[key]
        if isinstance(body, httpx.Response):
            return body
        return httpx.Response(200, json=body, headers=headers or {})

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


REPO = {"full_name": "a/b", "stargazers_count": 15, "owner": {"login": "someone"}}
ROUTES = {
    "/repos/a/b": REPO,
    "/repos/a/b/stargazers/history?1": [week(WEEK_2, 5), week(WEEK_1, 10)],
}


def source(client, **options) -> GitHub:
    return GitHub(client, sleep=lambda _: None, **options)


def test_the_full_history_returns_weeks_and_the_current_count():
    client, _ = answer(ROUTES)

    stars = source(client).full_history("a/b")

    assert (stars.repo, stars.full_name, stars.stars) == ("a/b", "a/b", 15)
    assert [(w.repo, w.week, w.stars) for w in stars.weeks] == [
        ("a/b", date(2024, 1, 7), 10),
        ("a/b", date(2024, 1, 14), 5),
    ]


def test_the_history_follows_pages_until_a_short_one():
    page = [week(WEEK_1 - 604800 * i, 1) for i in range(30)]
    routes = {
        "/repos/a/b": {**REPO, "stargazers_count": 31},
        "/repos/a/b/stargazers/history?1": page,
        "/repos/a/b/stargazers/history?2": [week(WEEK_1 - 604800 * 30, 1)],
    }
    client, calls = answer(routes)

    stars = source(client).full_history("a/b")

    assert len(stars.weeks) == 31
    assert len(calls) == 3


def test_recent_reads_only_the_first_page():
    page = [week(WEEK_1 - 604800 * i, 1) for i in range(30)]
    client, calls = answer({"/repos/a/b": REPO, "/repos/a/b/stargazers/history?1": page})

    assert len(source(client).recent("a/b").weeks) == 30
    assert len(calls) == 2


def test_a_history_that_does_not_add_up_is_an_error():
    routes = {**ROUTES, "/repos/a/b": {**REPO, "stargazers_count": 100}}
    client, _ = answer(routes)

    with pytest.raises(SourceError, match="a/b"):
        source(client).full_history("a/b")


def test_a_star_arriving_while_paginating_is_tolerated():
    routes = {**ROUTES, "/repos/a/b": {**REPO, "stargazers_count": 18}}
    client, _ = answer(routes)

    assert source(client).full_history("a/b").stars == 18


def test_a_moved_repo_reports_its_canonical_name():
    routes = {**ROUTES, "/repos/a/b": {**REPO, "full_name": "new/b"}}
    client, _ = answer(routes)

    assert source(client).full_history("a/b").full_name == "new/b"


def test_a_missing_repo_is_a_source_error():
    client, _ = answer({"/repos/a/b": httpx.Response(404, json={})})

    with pytest.raises(SourceError, match="404"):
        source(client).full_history("a/b")


def test_the_token_goes_in_the_header_and_never_in_an_error():
    client, calls = answer({"/repos/a/b": httpx.Response(500, json={})})

    with pytest.raises(SourceError) as error:
        source(client, token="s3cret").full_history("a/b")

    assert calls[0].headers["authorization"] == "Bearer s3cret"
    assert "s3cret" not in str(error.value)


def test_requests_stop_at_the_budget():
    client, calls = answer(ROUTES)

    with pytest.raises(BudgetExhausted):
        source(client, budget=1).full_history("a/b")

    assert len(calls) == 1


def test_requests_stop_when_the_quota_runs_low():
    client, calls = answer(ROUTES, headers={"x-ratelimit-remaining": "50"})

    with pytest.raises(BudgetExhausted):
        source(client, token="t").full_history("a/b")

    assert len(calls) == 1


def test_a_quota_of_zero_raises_rate_limited_with_its_reset():
    limited = httpx.Response(
        403, headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1700000000"}
    )
    client, _ = answer({"/repos/a/b": limited})

    with pytest.raises(RateLimited) as error:
        source(client).full_history("a/b")

    assert error.value.reset_at == datetime.fromtimestamp(1700000000, UTC)


def test_retry_after_is_honoured_before_retrying():
    responses = iter(
        [httpx.Response(429, headers={"retry-after": "7"}), httpx.Response(200, json=REPO)]
    )
    waits = []

    def handler(request):
        if request.url.path.endswith("/history"):
            return httpx.Response(200, json=[week(WEEK_2, 5), week(WEEK_1, 10)])
        return next(responses)

    client = httpx.Client(transport=httpx.MockTransport(handler))

    GitHub(client, sleep=waits.append).full_history("a/b")

    assert 7 in waits


def test_requests_are_spaced_out():
    client, _ = answer(ROUTES)
    waits = []

    GitHub(client, sleep=waits.append, interval=1.0).full_history("a/b")

    assert waits == [1.0]


def test_a_renamed_repo_is_followed_through_its_redirect():
    def handler(request):
        if request.url.path == "/repos/old/b":
            return httpx.Response(301, headers={"location": "https://api.github.com/repos/new/b"})
        return httpx.Response(200, json={"full_name": "new/b", "stargazers_count": 1})

    client = httpx.Client(transport=httpx.MockTransport(handler))

    assert source(client)._get("/repos/old/b")["full_name"] == "new/b"


def limited_then_ok(retry_after: str):
    """El repo responde 429 con ese `retry-after` y después 200."""
    responses = iter(
        [httpx.Response(429, headers={"retry-after": retry_after}), httpx.Response(200, json=REPO)]
    )

    def handler(request):
        if request.url.path.endswith("/history"):
            return httpx.Response(200, json=[week(WEEK_2, 5), week(WEEK_1, 10)])
        return next(responses)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_a_retry_after_longer_than_two_minutes_stops_instead_of_waiting():
    waits = []

    with pytest.raises(RateLimited):
        GitHub(limited_then_ok("3600"), sleep=waits.append).full_history("a/b")

    assert waits == []


@pytest.mark.parametrize("retry_after", ["-5", "inf", "nan", "-inf", "pronto"])
def test_an_invalid_retry_after_stops_instead_of_waiting(retry_after):
    waits = []

    with pytest.raises(RateLimited):
        GitHub(limited_then_ok(retry_after), sleep=waits.append).full_history("a/b")

    assert waits == []


def test_a_wait_that_would_pass_the_deadline_stops_the_run():
    waits = []
    github = GitHub(limited_then_ok("30"), sleep=waits.append, deadline=10, clock=lambda: 0.0)

    with pytest.raises(RateLimited):
        github.full_history("a/b")

    assert waits == []


def test_no_request_is_made_once_the_deadline_has_passed():
    now = [0.0]
    client, calls = answer(ROUTES)
    github = GitHub(client, sleep=lambda _: None, deadline=10, clock=lambda: now[0])
    github.full_history("a/b")
    made = len(calls)
    now[0] = 10.0

    with pytest.raises(RateLimited):
        github.full_history("a/b")

    assert len(calls) == made


# --- Búsqueda de repos (8b) y cuota por recurso ---

FIXTURE = Path(__file__).parent / "fixtures/github/search_repositories.json"
SEARCH = json.loads(FIXTURE.read_text())
SEARCH_ITEM = SEARCH["items"][0]


def searching(pages: dict[int, object], headers: dict | None = None):
    """Responde `/search/repositories` por número de página; lo demás, como un repo de core."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.path != "/search/repositories":
            return httpx.Response(200, json=REPO, headers={"x-ratelimit-resource": "core"})
        body = pages[int(request.url.params["page"])]
        if isinstance(body, httpx.Response):
            return body
        default = {"x-ratelimit-resource": "search", "x-ratelimit-remaining": "29"}
        return httpx.Response(200, json=body, headers=headers or default)

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def page_with(**changes) -> dict:
    return {**SEARCH, "items": [{**SEARCH_ITEM, **changes}]}


def test_a_search_page_keeps_only_the_repo_fields_and_never_the_owner():
    client, calls = searching({1: SEARCH})

    page = source(client).search_repositories("language:Python stars:>=50", 1)

    assert (page.total_count, page.incomplete_results) == (5893, False)
    (repo,) = page.items
    assert repo == RepoCandidate(
        repo_id=1000000001,
        full_name="example-owner/sample-repo",
        description="Debloat any TV over Wi-Fi.",
        created_at=datetime(2026, 10, 17, 8, 12, 35, tzinfo=UTC),
        stars=62784,
        fork=False,
        archived=False,
        disabled=False,
        is_template=False,
        visibility="public",
        language="Python",
        topics=("adb", "android-tv", "debloat"),
        license="NOASSERTION",
        mirror_url=None,
    )
    assert not {"owner", "login", "avatar", "html_url"} & set(vars(repo))
    params = calls[0].url.params
    assert (params["q"], params["sort"], params["order"]) == (
        "language:Python stars:>=50",
        "stars",
        "desc",
    )
    assert (params["per_page"], params["page"]) == ("100", "1")


def test_nullable_search_fields_may_be_null():
    client, _ = searching({1: page_with(description=None, license=None, language=None)})

    (repo,) = source(client).search_repositories("q", 1).items

    assert (repo.description, repo.license, repo.language) == (None, None, None)


@pytest.mark.parametrize(
    "change",
    [
        {"is_template": None},
        {"stargazers_count": "62784"},
        {"stargazers_count": True},
        {"id": False},
        {"fork": 0},
        {"topics": "adb"},
        {"topics": ["adb", 3]},
        {"created_at": "ayer"},
        {"license": {"spdx_id": 7}},
        {"full_name": None},
    ],
)
def test_a_search_item_with_an_unexpected_shape_is_malformed(change):
    client, _ = searching({1: page_with(**change)})

    with pytest.raises(MalformedResponse):
        source(client).search_repositories("q", 1)


def test_a_search_item_missing_a_required_field_is_malformed():
    item = {k: v for k, v in SEARCH_ITEM.items() if k != "is_template"}
    client, _ = searching({1: {**SEARCH, "items": [item]}})

    with pytest.raises(MalformedResponse):
        source(client).search_repositories("q", 1)


def test_a_search_answer_that_is_not_json_is_malformed():
    client, _ = searching({1: httpx.Response(200, text="<html>")})

    with pytest.raises(MalformedResponse):
        source(client).search_repositories("q", 1)


def test_a_rejected_query_is_a_source_error():
    client, _ = searching({1: httpx.Response(422, json={"message": "Validation Failed"})})

    with pytest.raises(SourceError, match="422"):
        source(client).search_repositories("q", 1)


def test_with_a_token_the_search_quota_does_not_trip_the_core_reserve():
    client, calls = searching({1: SEARCH, 2: SEARCH})
    github = source(client, token="t")

    github.search_repositories("q", 1)
    github.search_repositories("q", 2)

    assert len(calls) == 2


def test_a_low_search_quota_stops_searching_but_not_core():
    headers = {"x-ratelimit-resource": "search", "x-ratelimit-remaining": "1"}
    client, calls = searching({1: SEARCH, 2: SEARCH}, headers=headers)
    github = source(client, token="t")
    github.search_repositories("q", 1)

    with pytest.raises(BudgetExhausted):
        github.search_repositories("q", 2)

    github._get("/repos/a/b")
    assert len(calls) == 2


def test_a_low_core_quota_still_lets_the_search_run():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/search/repositories":
            headers = {"x-ratelimit-resource": "search", "x-ratelimit-remaining": "29"}
            return httpx.Response(200, json=SEARCH, headers=headers)
        headers = {"x-ratelimit-resource": "core", "x-ratelimit-remaining": "50"}
        return httpx.Response(200, json=REPO, headers=headers)

    github = source(httpx.Client(transport=httpx.MockTransport(handler)), token="t")
    github._get("/repos/a/b")

    assert len(github.search_repositories("q", 1).items) == 1
    with pytest.raises(BudgetExhausted):
        github._get("/repos/a/b")


def test_an_exhausted_search_quota_raises_rate_limited_with_its_reset():
    limited = httpx.Response(
        403,
        headers={
            "x-ratelimit-resource": "search",
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": "1700000000",
        },
    )
    client, _ = searching({1: limited})

    with pytest.raises(RateLimited) as error:
        source(client, token="t").search_repositories("q", 1)

    assert error.value.reset_at == datetime.fromtimestamp(1700000000, UTC)
