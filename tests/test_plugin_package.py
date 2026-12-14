"""Keep portable and compatibility connections, branding and review materials consistent."""

from __future__ import annotations

import base64
import json
import struct
import tomllib
from importlib.resources import files
from pathlib import Path

from tests.test_server_http import STUDY_TOOL_NAMES, TOOL_NAMES, http_session

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin/getbible"


def test_plugin_metadata_and_assets_are_self_contained() -> None:
    portable = json.loads((PLUGIN / "plugin.json").read_text())
    compatibility = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())
    assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert portable["name"] == PLUGIN.name == compatibility["name"]
    assert portable["version"] == compatibility["version"]
    interface = portable["extensions"]["com.openai"]["interface"]
    assert interface == compatibility["interface"]
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["urls"]
    assert portable["homepage"] == metadata["Homepage"]
    assert interface["websiteURL"].rstrip("/").lower() == metadata["Documentation"].lower()
    assert interface["supportURL"] == metadata["Support"]
    assert interface["category"] == "Education & Research"
    assert len(interface["shortDescription"]) <= 30
    assert len(interface["defaultPrompt"]) == 3
    for policy in ("privacyPolicyURL", "termsOfServiceURL"):
        assert "/blob/main/docs/" not in interface.get(policy, "")
    assert portable["author"]["url"] == metadata["Homepage"]
    assert interface["capabilities"] == ["Read"]
    assert compatibility["mcpServers"] == "./.mcp.json"
    assert "apps" not in portable["extensions"]["com.openai"]
    for field in ("logo", "composerIcon"):
        asset = PLUGIN / interface[field]
        assert asset.resolve().is_relative_to(PLUGIN.resolve())
        assert asset.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", asset.read_bytes()[16:24])
        assert width == height
        assert width >= (256 if field == "logo" else 48)


def test_review_and_bundled_study_guidance_use_only_the_study_tools() -> None:
    manifest = json.loads((PLUGIN / "plugin.json").read_text())
    review = manifest["extensions"]["com.openai"]["review"]
    cases = review["test_cases"]
    assert len(cases["positive"]) == 5
    assert len(cases["negative"]) == 3
    assert review["prompts"] == [case["prompt"] for case in cases["positive"]]
    for case in cases["positive"]:
        assert set(case["tools_triggered"].split(", ")) <= STUDY_TOOL_NAMES
    suite = json.loads((PLUGIN / "test-cases.json").read_text())
    for case in suite["cases"]:
        assert set(case["expected_tools"]) <= STUDY_TOOL_NAMES
    skill = PLUGIN / "skills" / "bible-study"
    guide = (skill / "SKILL.md").read_text()
    assert "(references/study-resources.md)" in guide
    assert "https://app.getbible.life/" in guide
    instructions = guide + (skill / "references" / "study-resources.md").read_text()
    for name in STUDY_TOOL_NAMES:
        assert name in instructions
    for name in TOOL_NAMES - STUDY_TOOL_NAMES:
        assert name not in instructions


def test_connection_and_review_materials_use_the_official_anonymous_endpoint() -> None:
    portable = json.loads((PLUGIN / "mcp.json").read_text())
    compatibility = json.loads((PLUGIN / ".mcp.json").read_text())
    assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
    assert portable["mcpServers"] == {
        "getbible": {
            "type": "streamable-http",
            "url": "https://mcp.getbible.net/",
            "extensions": {"com.openai": {"auth": {"type": "none"}}},
        }
    }
    assert compatibility == {
        "mcpServers": {"getbible": {"type": "http", "url": "https://mcp.getbible.net/"}}
    }
    submission = json.loads((PLUGIN / "submission.json").read_text())
    assert submission["connection"]["server_url"] == "https://mcp.getbible.net/"
    assert submission["connection"]["authentication"] == "none"
    assert submission["connection"]["custom_ui"] is False
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["urls"]
    manifest = json.loads((PLUGIN / "plugin.json").read_text())
    interface = manifest["extensions"]["com.openai"]["interface"]
    assert submission["plugin_package_version"] == manifest["version"]
    assert submission["listing"]["website_url"] == interface["websiteURL"]
    assert submission["listing"]["support_url"] == metadata["Support"]
    assert submission["starter_prompts"] == interface["defaultPrompt"]
    assert submission["listing"]["documentation_url"] == metadata["Documentation"]
    assert (PLUGIN / submission["listing"]["logo_path"]).is_file()
    assert (PLUGIN / submission["test_cases_path"]).is_file()


async def test_discovered_branding_and_static_tool_catalog_match_the_runtime() -> None:
    async with http_session() as (client, http):
        assert client.server_info is not None and client.server_info.icons
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["urls"]
        assert client.server_info.website_url == metadata["Homepage"]
        discovery = (await http.get("/")).json()
        assert discovery["documentation"] == metadata["Documentation"]
        assert discovery["streamable_http"] != discovery["documentation"]
        icon = client.server_info.icons[0]
        assert icon.mime_type == "image/png"
        assert icon.sizes == ["230x230"]
        expected_icon = files("getbible_mcp").joinpath("assets", "icon.png").read_bytes()
        assert base64.b64decode(icon.src.split(",", 1)[1], validate=True) == expected_icon
        catalog = json.loads((ROOT / "site/v2/tool-catalog.json").read_text())
        for profile, expected in (("full", TOOL_NAMES), ("study", STUDY_TOOL_NAMES)):
            names = {item["name"] for item in catalog["tools"] if profile in item["profiles"]}
            assert names == expected
