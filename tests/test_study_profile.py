"""The study profile exposes the same bounded set of operations on both transports."""

from __future__ import annotations

import os
import sys
from typing import Any

import httpx
import httpx2
import pytest
from jsonschema import Draft202012Validator
from mcp import Client, MCPError, StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
from mcp_types.version import LATEST_PROTOCOL_VERSION
from test_server_http import (
    DOC_URIS,
    STUDY_TOOL_NAMES,
    TOOL_NAMES,
    http_session,
    structured_result,
)

from getbible_mcp import create_app, create_runtime

DEVELOPER_TOOLS = TOOL_NAMES - STUDY_TOOL_NAMES


async def assert_study_surface(session: Client) -> None:
    tools = (await session.list_tools()).tools
    assert {tool.name for tool in tools} == STUDY_TOOL_NAMES
    assert session.protocol_version == LATEST_PROTOCOL_VERSION
    assert session.instructions
    assert all(name not in session.instructions for name in DEVELOPER_TOOLS)
    for tool in tools:
        assert tool.description
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.idempotent_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.annotations.open_world_hint is True
        assert tool.output_schema is not None
        Draft202012Validator.check_schema(tool.input_schema)
        Draft202012Validator.check_schema(tool.output_schema)
        assert tool.input_schema["additionalProperties"] is False
        assert "operation_id" not in tool.input_schema["properties"]
        assert all(name not in tool.description for name in DEVELOPER_TOOLS)

    resources = (await session.list_resources()).resources
    assert {str(r.uri) for r in resources} == DOC_URIS - {"getbible://docs/api"}
    for resource in resources:
        text = (await session.read_resource(str(resource.uri))).contents[0].text
        assert text.strip()
        assert all(name not in text for name in DEVELOPER_TOOLS)
    assert not (await session.list_prompts()).prompts

    # A client may retain a complete tool list from a previous connection.
    for name in sorted(DEVELOPER_TOOLS):
        rejected = await session.call_tool(name, {})
        assert rejected.is_error
        assert f"Unknown tool: {name}" in rejected.content[0].text
    for uri in ("getbible://docs/api", "getbible://openapi/query/v3"):
        with pytest.raises(MCPError, match="Unknown resource"):
            await session.read_resource(uri)
    with pytest.raises(MCPError):
        await session.get_prompt("design_getbible_integration", {"application": "study"})


async def test_study_profile_over_streamable_http_and_stdio() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "getbible_mcp", "--transport", "stdio", "--profile", "study"],
        env={**os.environ, "GETBIBLE_MCP_PROFILE": "full"},
    )
    async with (
        http_session(profile="study", path="/") as (http, _),
        Client(params, cache=None) as stdio,
    ):
        await assert_study_surface(http)
        await assert_study_surface(stdio)
        assert http.instructions == stdio.instructions
        assert (await http.list_tools()).tools == (await stdio.list_tools()).tools


@pytest.mark.parametrize("explicit", [True, False])
async def test_embedded_app_profile_selection(
    monkeypatch: pytest.MonkeyPatch, explicit: bool
) -> None:
    monkeypatch.setenv("GETBIBLE_MCP_PROFILE", "full" if explicit else "study")
    app = create_app(profile="study") if explicit else create_app()
    async with (
        app.router.lifespan_context(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app), base_url="http://testserver"
        ) as http,
        Client(
            streamable_http_client(
                "http://testserver/mcp", http_client=http, terminate_on_close=False
            ),
            cache=None,
        ) as session,
    ):
        assert {tool.name for tool in (await session.list_tools()).tools} == STUDY_TOOL_NAMES
        assert (await http.get("/healthz")).json()["profile"] == "study"
        discovery = (await http.get("/")).json()
        assert discovery["profile"] == "study"
        assert "apis" not in discovery


def test_unknown_profile_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GETBIBLE_MCP_PROFILE", "studyy")
    with pytest.raises(ValueError, match="profile"):
        create_runtime()


async def test_study_tools_reject_undeclared_inputs_before_fetching() -> None:
    calls: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url)
        return httpx.Response(200, json={})

    async with http_session(handler, profile="study") as (session, _):
        for name, args in (
            ("query_verses", {"references": "John 3:16", "operation_id": "getScripture"}),
            ("list_dictionaries", {"profile": "full"}),
            ("list_translations", {"limit": 26}),
            ("list_translations", {"offset": -1}),
            ("list_chapters", {"translation": "kjv", "book": True}),
            ("search_verses", {"search": "mercy", "limit": True}),
            ("search_verses", {"search": "mercy", "book": [True]}),
        ):
            assert (await session.call_tool(name, args)).is_error
    assert calls == []


async def test_study_translations_filter_before_paging_and_preserve_edition_terms() -> None:
    catalog = {
        "aov": {"translation": "Ou Vertaling", "language": "Afrikaans", "lang": "af"},
        "asv": {"translation": "American Standard Version", "language": "English", "lang": "en"},
        "kjv": {
            "translation": "King James Version",
            "language": "English",
            "lang": "en",
            "distribution_license": "Fixture terms",
            "distribution_history": [{"version": "1.2"}],
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.getbible.net/v3/translations.json"
        return httpx.Response(200, json=catalog, headers={"cache-control": "max-age=120"})

    async with http_session(handler, profile="study") as (session, _):

        async def page(query: str, offset: int = 0) -> dict[str, Any]:
            return structured_result(
                await session.call_tool(
                    "list_translations", {"query": query, "limit": 1, "offset": offset}
                )
            )

        first = await page(" ENGLISH ")
        assert first["total"] == 2 and first["count"] == 1 and first["next_offset"] == 1
        assert first["data"] == {"asv": catalog["asv"]}
        last = await page("English", first["next_offset"])
        assert last["offset"] == 1 and last["next_offset"] is None
        assert last["data"] == {"kjv": catalog["kjv"]}
        assert last["source"]["api_version"] == "v3"
        assert 0 <= last["cache"]["remaining_ttl_seconds"] <= 120
        assert (await page("AOV"))["data"] == {"aov": catalog["aov"]}
        assert (await page("King James"))["data"] == last["data"]
        empty = await page("unavailable")
        assert empty["data"] == {} and empty["total"] == 0 and empty["next_offset"] is None
