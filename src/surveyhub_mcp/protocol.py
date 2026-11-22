"""Protocol policy: SurveyHub serves MCP 2026-07-28 only."""

from __future__ import annotations

from typing import Any

from mcp.shared.exceptions import MCPError
from mcp_types import UNSUPPORTED_PROTOCOL_VERSION, UnsupportedProtocolVersionErrorData
from mcp_types.version import MODERN_PROTOCOL_VERSIONS

SERVED_PROTOCOL_VERSIONS: tuple[str, ...] = MODERN_PROTOCOL_VERSIONS

_REJECT_MESSAGE = (
    "SurveyHub MCP serves MCP 2026-07-28 only; the initialize handshake is not supported. "
    "Use server/discover and per-request _meta, then reconnect if this connection was opened by a legacy client."
)


def unsupported_protocol_error(requested: str | None = None) -> MCPError:
    """Build the typed -32022 error without depending on SDK-private helpers."""
    if isinstance(requested, str):
        data = UnsupportedProtocolVersionErrorData(
            supported=list(SERVED_PROTOCOL_VERSIONS), requested=requested
        ).model_dump(mode="json")
    else:
        data = {"supported": list(SERVED_PROTOCOL_VERSIONS)}
    return MCPError(code=UNSUPPORTED_PROTOCOL_VERSION, message=_REJECT_MESSAGE, data=data)


async def modern_only_middleware(context: Any, call_next: Any) -> Any:
    """Reject the legacy handshake and every request from a legacy-era connection."""
    if context.method == "initialize":
        requested = (context.params or {}).get("protocolVersion")
        raise unsupported_protocol_error(requested if isinstance(requested, str) else None)
    if context.request_id is not None and context.protocol_version not in SERVED_PROTOCOL_VERSIONS:
        raise unsupported_protocol_error(
            context.protocol_version if isinstance(context.protocol_version, str) else None
        )
    return await call_next(context)
