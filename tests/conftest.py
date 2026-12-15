"""Shared offline fixtures for the vLex MCP test suite."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace

import httpx
import pytest
from mcp import Client
from samples import PROMPT_SAMPLES, WRITE_SAMPLES

from vlex_mcp import server
from vlex_mcp.catalog import TOOL_METADATA
from vlex_mcp.client import VLexClient
from vlex_mcp.config import Settings
from vlex_mcp.server import set_client


@pytest.fixture
async def mocked_vlex_client() -> AsyncIterator[VLexClient]:
    """Install a vLex client whose network traffic must be intercepted by respx."""
    async with httpx.AsyncClient() as http_client:
        client = VLexClient(
            Settings(
                api_key="test-subscription-key",
                max_retries=2,
                backoff_base_seconds=0.01,
                max_backoff_seconds=0.02,
            ),
            http_client=http_client,
        )
        set_client(client)
        try:
            yield client
        finally:
            set_client(None)


@pytest.fixture
def gold_adapter(monkeypatch):
    """Run the shared contract against the actual MCP server and a recording HTTP transport."""

    @asynccontextmanager
    async def factory(contract):
        mutations = []
        status = 200
        detail = ""

        def respond(request):
            if request.method != "GET":
                mutations.append(request)
            if status is None:
                raise httpx.ReadTimeout(detail, request=request)
            return httpx.Response(status, json={"detail": detail})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            vendor = VLexClient(Settings(api_key="synthetic", max_retries=0), http_client=http)
            monkeypatch.setattr(server, "_client", vendor)
            async with Client(server.mcp, cache=None) as client:

                async def error_probe(code, marker):
                    nonlocal status, detail
                    status = {
                        "AUTH_FAILED": 401,
                        "PERMISSION_DENIED": 403,
                        "NOT_FOUND": 404,
                        "VALIDATION_ERROR": 422,
                        "RATE_LIMITED": 429,
                        "UPSTREAM_ERROR": 503,
                        "TIMEOUT": None,
                        "UNSUPPORTED": 405,
                    }[code]
                    detail = marker
                    response = await client.call_tool("list_research_jurisdictions", {})
                    assert response.is_error
                    return response.content[0].text

                yield SimpleNamespace(
                    server=server.mcp,
                    client=client,
                    prompt_samples=PROMPT_SAMPLES,
                    tool_samples=WRITE_SAMPLES,
                    mutations=mutations,
                    metadata=TOOL_METADATA,
                    error_probe=error_probe,
                    stdio=contract["package"] + ".server:main",
                    stdio_env={"VLEX_MCP_TRANSPORT": "stdio"},
                )

    return factory
