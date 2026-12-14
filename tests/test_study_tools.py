"""Exercise fixed study tools through the Streamable HTTP client."""

from __future__ import annotations

from typing import Any, Literal

import httpx
import pytest
from jsonschema import Draft202012Validator
from test_server_http import http_session, structured_result

from getbible_mcp.client import UpstreamError
from getbible_mcp.study import _passage_entries

DICTIONARY = {"dictionary": "strongsgreek"}
COMMENTARY = {"commentary": "jfb"}
CHAPTER = {**COMMENTARY, "book": 43, "chapter": 3}


@pytest.mark.parametrize("profile", ["full", "study"])
async def test_study_documents_use_fixed_routes_and_preserve_native_data(
    profile: Literal["full", "study"],
) -> None:
    entry = {
        "schema": "getbible-dictionary-entry-v1",
        **DICTIONARY,
        "language": "en",
        "id": "G3056--2",
        "key": "λόγος",
        "occurrence": 2,
        "text": "Second definition.",
        "see_also": [{"id": "G3004", "key": "λέγω"}],
    }
    documents = [
        (
            "list_dictionaries",
            {},
            "dictionaries",
            "dictionaries.json",
            {
                "schema": "getbible-dictionaries-catalog-v1",
                "dictionaries": [{"id": "strongsgreek"}],
            },
        ),
        (
            "get_dictionary_metadata",
            DICTIONARY,
            "dictionaries",
            "strongsgreek/metadata.json",
            {"schema": "getbible-dictionary-metadata-v1", "id": "strongsgreek", "license": "CC0"},
        ),
        (
            "get_dictionary_entry",
            {**DICTIONARY, "entry": entry["id"]},
            "dictionaries",
            "strongsgreek/G3056--2.json",
            entry,
        ),
        (
            "list_commentaries",
            {},
            "commentaries",
            "commentaries.json",
            {"schema": "getbible-commentaries-catalog-v1", "commentaries": [{"id": "jfb"}]},
        ),
        (
            "get_commentary_metadata",
            COMMENTARY,
            "commentaries",
            "jfb/metadata.json",
            {"schema": "getbible-commentary-metadata-v1", "id": "jfb", "license": "CC0"},
        ),
        (
            "get_commentary_books",
            COMMENTARY,
            "commentaries",
            "jfb/books.json",
            {"schema": "getbible-commentary-books-v1", **COMMENTARY, "books": [{"book": 43}]},
        ),
    ]
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        *_, payload = documents[len(calls)]
        calls.append(str(request.url))
        return httpx.Response(200, json=payload, headers={"cache-control": "max-age=120"})

    async with http_session(handler, profile=profile) as (session, _):
        tools = {tool.name: tool for tool in (await session.list_tools()).tools}
        for name, arguments, service, path, document in documents:
            tool = tools[name]
            assert set(tool.input_schema["properties"]) == set(arguments)
            result = structured_result(await session.call_tool(name, arguments))
            assert tool.output_schema is not None
            Draft202012Validator(tool.output_schema).validate(result)
            assert result["data"] == document
            assert result["source"]["service"] == service
            assert result["source"]["api_version"] == "v1"
            assert (
                result["source"]["url"] == calls[-1] == f"https://{service}.getbible.net/v1/{path}"
            )
            assert 0 <= result["cache"]["remaining_ttl_seconds"] <= 120
    assert len(calls) == len(documents)


def chapter_document(chapter: int = 3) -> dict[str, Any]:
    location = {"book": 43, "chapter": chapter}
    entries = [{**location, "verse": 0, "text": "Introduction"}]
    if chapter:
        entries.extend(
            [
                {
                    **location,
                    "verse": 14,
                    "verses": [14, 15, 16],
                    "osis": "John.3.14",
                    "text": "Range",
                },
                {**location, "verse": 16, "text": "Individual"},
                {**location, "verse": 17, "verses": [17, 19], "text": "Disjoint"},
            ]
        )
    return {
        "schema": "getbible-commentary-chapter-v1",
        **COMMENTARY,
        **location,
        "language": "en",
        "name": "John",
        "entries": entries,
    }


@pytest.mark.parametrize("profile", ["full", "study"])
async def test_commentary_ranges_include_exact_intersections_and_separate_introductions(
    profile: Literal["full", "study"],
) -> None:
    chapter = chapter_document()
    intro = chapter_document(0)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        document = {
            "https://commentaries.getbible.net/v1/jfb/43/3.json": chapter,
            "https://commentaries.getbible.net/v1/jfb/43/0.json": intro,
        }[str(request.url)]
        return httpx.Response(200, json=document, headers={"cache-control": "no-store"})

    async with http_session(handler, profile=profile) as (session, _):
        name = "get_commentary_passage"
        tool = next(t for t in (await session.list_tools()).tools if t.name == name)
        assert tool.output_schema is not None
        for bounds, matches in (
            ({"verse": 16}, [1, 2]),
            ({"verse": 15, "end_verse": 17}, [1, 2, 3]),
            ({"verse": 18}, []),
            ({"verse": 0}, [0]),
            ({"verse": 0, "chapter": 0}, [0]),
        ):
            params = {**CHAPTER, **bounds}
            result = structured_result(await session.call_tool(name, params))
            Draft202012Validator(tool.output_schema).validate(result)
            source = chapter if params["chapter"] else intro
            selected = [source["entries"][i] for i in matches]
            assert result["data"] == {**source, "entries": selected}
            assert result["verse"] == params["verse"]
            assert result["end_verse"] == params.get("end_verse", params["verse"])
            assert result["source"]["service"] == "commentaries"
            assert result["cache"]["cacheable"] is False


@pytest.mark.parametrize("coverage", [None, [], [14, "16"], [14, True], [14, -1], 16])
def test_malformed_coverage_does_not_masquerade_as_an_empty_passage(coverage: Any) -> None:
    chapter = chapter_document()
    chapter["entries"][1]["verses"] = coverage
    with pytest.raises(UpstreamError, match="coverage"):
        _passage_entries(chapter, 16, 16)


async def test_invalid_study_inputs_do_not_request_upstream_data() -> None:
    def reject_network(_: httpx.Request) -> httpx.Response:
        pytest.fail("Invalid study parameters reached the API")

    async with http_session(reject_network) as (session, _):
        for invalid in (
            {"book": 84},
            {"book": True},
            {"chapter": -1},
            {"chapter": 0},
            {"verse": "16"},
            {"verse": 0, "end_verse": 1},
            {"end_verse": 15},
            {"end_verse": False},
        ):
            result = await session.call_tool(
                "get_commentary_passage", {**CHAPTER, "verse": 16, **invalid}
            )
            assert result.is_error
        for entry in ("", "../index", "metadata", "index"):
            result = await session.call_tool("get_dictionary_entry", {**DICTIONARY, "entry": entry})
            assert result.is_error


async def test_mismatched_documents_and_native_rate_limits_are_errors() -> None:
    responses = iter(
        [
            httpx.Response(200, json={**chapter_document(), "chapter": 4}),
            httpx.Response(
                200, json={"schema": "getbible-dictionary-entry-v1", **DICTIONARY, "id": "G2"}
            ),
            httpx.Response(429, json={"error": "limited"}, headers={"retry-after": "60"}),
        ]
    )
    async with http_session(lambda _: next(responses)) as (session, _):
        chapter = await session.call_tool("get_commentary_passage", {**CHAPTER, "verse": 16})
        entry = await session.call_tool("get_dictionary_entry", {**DICTIONARY, "entry": "G1"})
        assert chapter.is_error and entry.is_error
        failed = await session.call_tool("list_commentaries", {})
        assert failed.is_error and failed.structured_content is not None
        result = failed.structured_content["result"]
        assert result["source"]["status_code"] == 429
        assert result["source"]["headers"]["retry-after"] == "60"
        assert result["data"] == {"error": "limited"}
        assert result["cache"]["cacheable"] is False
