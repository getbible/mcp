"""Check public bookmark tools, source identities, paging and failure behavior via MCP."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from jsonschema import Draft202012Validator
from test_server_http import http_session, structured_result

BASE = "https://bookmarks.getbible.net/v1/"
ITEM = {
    "id": "spiritual-rebirth",
    "name": "Spiritual Rebirth",
    "aliases": ["Born Again"],
    "color": "#6ee7b7",
    "default": True,
    "verses": 2,
}
OTHER = {**ITEM, "id": "hope", "name": "Hope", "aliases": [], "verses": 0}
CATALOG = {"schema_version": 1, "topics": [ITEM, OTHER]}
LABELS = {
    "schema_version": 1,
    "locale": "af",
    "topics": {"spiritual-rebirth": "Geestelike wedergeboorte"},
}
TOPIC = {
    "schema_version": 1,
    **ITEM,
    "names": {"en": ITEM["name"], "af": LABELS["topics"][ITEM["id"]]},
    "verses": [[24, 31, 33], [43, 3, 16]],
}
CHAPTER = {
    "schema_version": 1,
    "book": 43,
    "chapter": 3,
    "verses": {"3": ["spiritual-rebirth"], "16": ["free-will", "spiritual-rebirth"]},
}
COORDINATES = {"book": 43, "chapter": 3, "verse": 16}


async def test_topic_search_uses_only_catalog_and_requested_locale() -> None:
    urls = []

    def handler(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        assert request.method == "GET"
        if str(request.url) == BASE + "locales/af.json":
            return httpx.Response(200, json=LABELS, headers={"cache-control": "no-store"})
        assert str(request.url) == BASE + "topics.json"
        return httpx.Response(200, json=CATALOG, headers={"cache-control": "max-age=60"})

    async with http_session(handler, profile="study") as (session, _):
        for term in ("  rebirth ", "BORN AGAIN", "spiritual-re"):
            page = structured_result(await session.call_tool("list_topics", {"query": term}))
            assert page["data"]["topics"] == [ITEM]
            assert page["locale_source"] is None
            assert page["localized_names"] == {}
        assert urls == [BASE + "topics.json"] * 3

        localized = structured_result(
            await session.call_tool("list_topics", {"query": "Wedergeboorte", "locale": "af"})
        )
        assert localized["data"]["topics"] == [ITEM]
        assert localized["localized_names"] == LABELS["topics"]
        assert localized["source"]["url"] == BASE + "topics.json"
        assert localized["locale_source"]["url"] == BASE + "locales/af.json"
        assert 0 <= localized["cache"]["remaining_ttl_seconds"] <= 60
        assert localized["locale_cache"]["cacheable"] is False

        first = structured_result(await session.call_tool("list_topics", {"limit": 1}))
        assert first["data"]["topics"] == [ITEM]
        assert first["total"] == 2 and first["next_offset"] == 1
        last = structured_result(
            await session.call_tool("list_topics", {"locale": "af", "offset": 1})
        )
        assert last["data"]["topics"] == [OTHER]
        assert last["localized_names"] == {}
        assert last["next_offset"] is None
        missing = structured_result(await session.call_tool("list_topics", {"query": "unknown"}))
        assert missing["total"] == missing["count"] == 0
        assert missing["next_offset"] is None


async def test_get_topic_preserves_native_coordinates_and_metadata() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert str(request.url) == BASE + "topics/spiritual-rebirth.json"
        return httpx.Response(200, json=TOPIC)

    async with http_session(handler) as (session, _):
        tool = next(tool for tool in (await session.list_tools()).tools if tool.name == "get_topic")
        for offset, expected in [(0, [[24, 31, 33]]), (1, [[43, 3, 16]]), (2, [])]:
            args = {"topic_id": "spiritual-rebirth", "limit": 1, "offset": offset}
            result = structured_result(await session.call_tool("get_topic", args))
            Draft202012Validator(tool.output_schema).validate(result)
            assert result["data"] == {**TOPIC, "verses": expected}
            assert result["count"] == len(expected)
            assert result["offset"] == offset and result["total"] == 2
            assert result["next_offset"] == (1 if offset == 0 else None)
            assert result["source"]["service"] == "bookmarks"
            assert result["source"]["api_version"] == "v1"


async def test_verse_topics_are_scoped_to_the_selected_verse() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert str(request.url) == BASE + "verses/43/3.json"
        return httpx.Response(200, json=CHAPTER)

    async with http_session(handler, profile="study") as (session, _):
        for verse, ids in [
            (16, ["free-will", "spiritual-rebirth"]),
            (3, ["spiritual-rebirth"]),
            (2, []),
        ]:
            args = {**COORDINATES, "verse": verse}
            result = structured_result(await session.call_tool("get_verse_topics", args))
            assert result["data"] == {**args, "topic_ids": ids}


async def test_invalid_topic_inputs_are_rejected_before_network_access() -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        pytest.fail("Invalid arguments reached the upstream")

    async with http_session(handler, profile="study") as (session, _):
        for args in (
            {"limit": 0},
            {"limit": 101},
            {"limit": "3"},
            {"offset": -1},
            {"offset": False},
            {"query": "   "},
            {"query": "x" * 121},
            {"locale": "../fr"},
            {"locale": "EN"},
            {"operation_id": "getAll"},
        ):
            assert (await session.call_tool("list_topics", args)).is_error
        for args in (
            {},
            {"topic_id": "../topics"},
            {"topic_id": "Born Again"},
            {"topic_id": "a--b"},
            {"topic_id": "hope", "limit": True},
            {"topic_id": "hope", "offset": -1},
        ):
            assert (await session.call_tool("get_topic", args)).is_error
        for change in (
            {"book": 67},
            {"chapter": 151},
            {"verse": 0},
            {"verse": True},
            {"verse": 2001},
        ):
            assert (await session.call_tool("get_verse_topics", {**COORDINATES, **change})).is_error
        assert (await session.call_tool("get_verse_topics", {"book": 43, "chapter": 3})).is_error
    assert requests == []


async def test_bad_sources_and_failed_locale_are_never_reported_as_empty_results() -> None:
    replies: list[dict[str, Any]] = [
        {**CATALOG, "topics": [ITEM, {**OTHER, "verses": "0"}]},
        {**TOPIC, "id": "wrong"},
        {**TOPIC, "verses": [[43, 3, 16], [1, 0, 1]]},
        {**CHAPTER, "chapter": 4},
        {**CHAPTER, "verses": {"16": "bad"}},
        {**CHAPTER, "verses": {"016": ["free-will"]}},
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        if replies:
            return httpx.Response(200, json=replies.pop(0))
        if request.url.path.endswith("/topics.json"):
            return httpx.Response(200, json=CATALOG)
        return httpx.Response(404, json={"error": "missing locale"})

    async with http_session(handler) as (session, _):
        for name, args in [
            ("list_topics", {"limit": 1}),
            ("get_topic", {"topic_id": ITEM["id"]}),
            ("get_topic", {"topic_id": ITEM["id"], "limit": 1}),
            ("get_verse_topics", COORDINATES),
            ("get_verse_topics", COORDINATES),
            ("get_verse_topics", COORDINATES),
        ]:
            failed = await session.call_tool(name, args)
            assert failed.is_error
            assert failed.structured_content["result"]["cache"]["cacheable"] is False
        failed = await session.call_tool("list_topics", {"locale": "xx"})
        assert failed.is_error
        assert failed.structured_content["result"]["source"]["status_code"] == 404
        assert failed.structured_content["result"]["data"] == {"error": "missing locale"}
