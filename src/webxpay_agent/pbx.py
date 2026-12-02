"""Hutch PBX MCP server: office hours and call transfers."""

import asyncio
import logging

from livekit.agents import mcp

from . import config

logger = logging.getLogger(config.AI_AGENT_NAME)


class PbxMCPServer(mcp.MCPServerHTTP):
    """The Hutch PBX MCP server lists some tools twice (transfer_call, hangup_call,
    is_office_open, ...). LiveKit refuses duplicate tool names, so keep the first
    copy of each. Only `is_office_open` is given to the model (allowed_tools);
    transfers are made by the local transfer_to_team tool through call_tool()."""

    async def _list_raw_tools(self):
        tools = await super()._list_raw_tools()
        seen: set[str] = set()
        unique = []
        for tool in tools:
            if tool.name not in seen:
                seen.add(tool.name)
                unique.append(tool)
        return unique

    async def call_tool(self, name: str, arguments: dict) -> tuple[bool, str]:
        """Call a PBX tool from code. Returns (ok, text)."""
        if not self.initialized:
            await self.initialize()
        result = await self._call_tool(name, arguments)
        text = " ".join(getattr(c, "text", "") for c in result.content).strip()
        return not result.is_error, text


def connect_pbx(p_cid: str) -> PbxMCPServer | None:
    """The PBX server for one call, or None if MCP_SERVER_URL is not set.
    p_cid (the call's sip.p_cid) is how the PBX knows which live call to act on."""
    if not config.MCP_SERVER_URL:
        logger.warning("MCP_SERVER_URL is not set: transfer and office-hours tools are disabled")
        return None
    return PbxMCPServer(
        url=config.MCP_SERVER_URL,
        headers={"call_id": p_cid, "X-API-Key": config.MCP_API_KEY},
        allowed_tools=["is_office_open"],
    )


async def office_is_open(pbx: PbxMCPServer | None) -> bool | None:
    """True/False from the PBX, or None if it could not be checked."""
    if pbx is None:
        return None
    try:
        ok, text = await asyncio.wait_for(pbx.call_tool("is_office_open", {}), timeout=5)
    except Exception as e:  # noqa: BLE001
        logger.warning("is_office_open failed: %s", e)
        return None
    if not ok:
        logger.warning("is_office_open returned an error: %s", text)
        return None
    lowered = text.lower()
    return not ("closed" in lowered or "not open" in lowered)
