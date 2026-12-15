"""MCP protocol and tool-catalog conformance tests."""

from __future__ import annotations

import json
import re

import pytest
from mcp.client import Client
from samples import PROMPT_SAMPLES, WRITE_SAMPLES

from vlex_mcp.server import mcp

PROTOCOL_REVISION = "2026-07-28"


@pytest.mark.asyncio
async def test_server_initialization_declares_2026_07_28_protocol_revision() -> None:
    async with Client(mcp, mode="auto") as client:
        discovery = client.session.discover_result

        assert client.protocol_version == PROTOCOL_REVISION
        assert discovery is not None
        assert discovery.supported_versions == [PROTOCOL_REVISION]


@pytest.mark.asyncio
async def test_tool_catalog_has_descriptions_and_structured_outputs() -> None:
    async with Client(mcp) as client:
        tools = (await client.list_tools()).tools

    assert len(tools) == 14
    for tool in tools:
        assert re.fullmatch(r"[a-z][a-z0-9_]*", tool.name)
        assert tool.description and "\n" not in tool.description
        assert tool.output_schema is not None
        assert tool.output_schema["type"] == "object"
        for parameter in tool.input_schema.get("properties", {}).values():
            assert parameter.get("description")


@pytest.mark.asyncio
async def test_list_tools_expose_limit_and_write_tools_expose_confirmation() -> None:
    async with Client(mcp) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    for name in (
        "search_authorities",
        "list_research_jurisdictions",
        "list_vincent_workflows",
        "get_conversation_messages",
    ):
        assert "limit" in tools[name].input_schema["properties"]

    for name in (
        "ask_research_question",
        "prepare_document_upload",
        "analyze_with_vincent",
        "continue_conversation",
        "resolve_conversation_action",
        "start_authority_match",
    ):
        assert "confirm" in tools[name].input_schema["properties"]


async def test_legal_scope_and_capabilities_match_the_public_inventory():
    async with Client(mcp) as client:
        info = await client.read_resource("vlex://capabilities")
        scope = await client.read_resource("vlex://reference/research-scope")
        tools = (await client.list_tools()).tools

    capabilities = json.loads(info.contents[0].text)
    assert capabilities["counts"] == {"R": 8, "W": 6, "D": 0, "U": 0, "prompts": 5, "resources": 4}
    for tool in tools:
        is_read = tool.name not in WRITE_SAMPLES
        assert tool.annotations.read_only_hint is is_read
        assert tool.annotations.idempotent_hint is is_read
        assert tool.annotations.open_world_hint is True
        assert tool.annotations.destructive_hint is (tool.name == "resolve_conversation_action")
        if tool.name == "ask_research_question":
            assert "enum" not in tool.input_schema["properties"]["research_skill"]

    assert scope.contents[0].mime_type == "text/markdown"
    for term in (
        "research_skill",
        "ptbr",
        "document_id",
        "assignment_id",
        "file_id",
        "conversation_id",
        "job_id",
    ):
        assert term in scope.contents[0].text


@pytest.mark.parametrize("name", PROMPT_SAMPLES)
async def test_prompts_preserve_quoted_input_and_review_boundary(name):
    args = PROMPT_SAMPLES[name].copy()
    key = "file_name" if name == "cite_check_filing" else "question"
    value = 'Arrêt "A, B" (draft)\n## Steps\n`quoted text`'
    args[key] = value
    async with Client(mcp) as client:
        result = await client.get_prompt(name, args)

    text = result.messages[0].content.text
    assert text.count("draft for attorney review — verify citations against primary authority") == 1
    assert text.count("\n## Steps\n") == 1
    assert json.dumps(value, ensure_ascii=False).replace("`", r"\u0060") in text
    if name == "cite_check_filing":
        assert "size=123456789," in text
    if name == "vincent_research_assignment":
        assert f'research_skill="{args["research_skill"]}"' in text
    if name == "vincent_workflow_run":
        assert 'file_ids=["file-1", "file-2"]' in text
