import json

import pytest
from mcp import Client
from mcp.types import TextContent, TextResourceContents

from mcp_server.server import mcp


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as connected:
        yield connected


@pytest.mark.anyio
async def test_mcp_lists_read_and_write_tools(client: Client) -> None:
    tools = await client.list_tools()
    names = {tool.name for tool in tools.tools}

    assert names == {"check_health", "list_orders", "get_order", "create_order"}

    health_tool = next(tool for tool in tools.tools if tool.name == "check_health")
    create_tool = next(tool for tool in tools.tools if tool.name == "create_order")
    assert health_tool.annotations is not None
    assert health_tool.annotations.read_only_hint is True
    assert create_tool.annotations is not None
    assert create_tool.annotations.read_only_hint is False


@pytest.mark.anyio
async def test_check_health_tool_returns_ok_true(client: Client) -> None:
    result = await client.call_tool("check_health", {})

    assert result.is_error is False
    assert result.structured_content == {"ok": True}


@pytest.mark.anyio
async def test_create_and_get_order_tools(client: Client) -> None:
    created = await client.call_tool(
        "create_order",
        {"customer": "Acme", "item": "widget", "quantity": 3},
    )
    assert created.is_error is False
    order = created.structured_content
    assert order["customer"] == "Acme"
    assert order["quantity"] == 3

    fetched = await client.call_tool("get_order", {"order_id": order["id"]})
    assert fetched.is_error is False
    assert fetched.structured_content == order


@pytest.mark.anyio
async def test_health_resource_and_prompt(client: Client) -> None:
    resource = await client.read_resource("health://status")
    assert isinstance(resource.contents[0], TextResourceContents)
    assert json.loads(resource.contents[0].text) == {"ok": True}

    prompt = await client.get_prompt("diagnose_health", {})
    assert isinstance(prompt.messages[0].content, TextContent)
    assert "check_health" in prompt.messages[0].content.text
