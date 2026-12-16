"""Lazy client creation and a safe boundary for MCP tool failures."""

from __future__ import annotations

from typing import Any

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError

from vlex_mcp.client import VLexAPIError, VLexClient
from vlex_mcp.config import ConfigError, Settings
from vlex_mcp.paths import validate_path_arguments

CONFIGURATION_HELP = (
    "vLex configuration is missing or invalid. "
    "Set VLEX_API_KEY. "
    "Run vlex-mcp-setup for instructions, then restart the MCP server."
)


def validate_confirm(value: object) -> None:
    """Require a JSON boolean before the SDK can coerce strings or numbers."""
    if type(value) is not bool:
        raise ToolError(
            "VALIDATION_ERROR: confirm must be a boolean. Omit it for a preview or send true "
            "only after approval."
        )


class LazyClient:
    """Create a client only on tool use, never during initialize or tools/list."""

    def __init__(self) -> None:
        self._client: VLexClient | None = None

    def __getattr__(self, name: str) -> Any:
        if self._client is None:
            self._client = VLexClient(Settings.from_env())
        return getattr(self._client, name)

    async def __aenter__(self) -> LazyClient:
        return self

    async def __aexit__(self, *_args: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._client is not None:
            close = getattr(self._client, "aclose", None)
            if close is not None:
                await close()
            self._client = None


def safe_error(exc: Exception) -> ToolError:
    """Map error types/status codes; never interpolate exception or vendor text."""
    if isinstance(exc, ConfigError):
        return ToolError("AUTH_FAILED: " + CONFIGURATION_HELP)
    if isinstance(exc, VLexAPIError):
        status = exc.status_code
        if status == 401:
            message = "AUTH_FAILED: Authentication failed. Check credentials with vlex-mcp-setup."
        elif status == 403:
            message = "PERMISSION_DENIED: Access denied. Check account permissions and API scopes."
        elif status == 404:
            message = "NOT_FOUND: Resource not found. Check the record ID and account access."
        elif status in (405, 501):
            message = (
                "UNSUPPORTED: Operation unavailable. Check the enabled workflows and API version."
            )
        elif status == 429:
            message = "RATE_LIMITED: Rate limit reached. Wait and check any write before retrying."
        elif status in (400, 409, 422):
            message = "VALIDATION_ERROR: Request rejected. Check inputs and API configuration."
        elif isinstance(status, int) and 500 <= status <= 599:
            message = (
                "UPSTREAM_ERROR: Service unavailable. Check whether any write completed "
                "before retrying."
            )
        else:
            message = "UPSTREAM_ERROR: Unexpected response. Check inputs and API configuration."
        return ToolError(message)
    if isinstance(exc, httpx.TimeoutException):
        return ToolError(
            "TIMEOUT: The request timed out. Check whether any write completed before retrying."
        )
    if isinstance(exc, httpx.RequestError):
        return ToolError(
            "UPSTREAM_ERROR: Connection failed. "
            "Check connectivity and whether any write completed before retrying."
        )
    if type(exc) is ToolError:
        return exc
    if isinstance(exc, ValueError):
        return ToolError(
            "VALIDATION_ERROR: Invalid input. Check the tool schema and supplied values."
        )
    return ToolError(
        "UPSTREAM_ERROR: The operation failed. Check service availability and whether "
        "any write completed before retrying."
    )


class SafeMCPServer(MCPServer):
    """Translate failures before the SDK logs or returns their private details."""

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        if "confirm" in arguments:
            validate_confirm(arguments["confirm"])
        validate_path_arguments(name, arguments)
        try:
            return await super().call_tool(name, arguments, context)
        except UnexpectedToolError as exc:
            raise safe_error(exc.__cause__ or exc) from None
        except ToolError as exc:
            # The SDK wraps deliberate ToolErrors; classify the original typed failure.
            raise safe_error(exc.__cause__ or exc) from None
        except Exception as exc:
            raise safe_error(exc) from None
