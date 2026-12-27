import json
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_server.api_client import request

mcp = MCPServer(
    "fastapi-health",
    instructions=(
        "Use check_health to read GET /health. "
        "Use list_orders or get_order for read-only order lookups. "
        "Use create_order only when the user asks to create an order."
    ),
)


def _json(response_json: Any) -> str:
    return json.dumps(response_json)


def _raise_for_api_error(response) -> None:
    if response.is_success:
        return
    detail = response.text
    try:
        payload = response.json()
        detail = payload.get("detail", detail)
    except ValueError:
        pass
    raise ToolError(f"API {response.request.method} {response.request.url.path} failed: {detail}")


@mcp.tool(
    title="Check health",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def check_health() -> dict[str, bool]:
    """Call GET /health and return the API health payload."""
    response = request("GET", "/health")
    _raise_for_api_error(response)
    return response.json()


@mcp.tool(
    title="List orders",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def list_orders() -> list[dict[str, Any]]:
    """Call GET /orders and return every order."""
    response = request("GET", "/orders")
    _raise_for_api_error(response)
    return response.json()


@mcp.tool(
    title="Get order",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def get_order(
    order_id: Annotated[str, Field(description="Order id returned by create_order.")],
) -> dict[str, Any]:
    """Call GET /orders/{order_id} and return one order."""
    response = request("GET", f"/orders/{order_id}")
    if response.status_code == 404:
        raise ToolError(f"No order with id {order_id}. Use list_orders to find ids.")
    _raise_for_api_error(response)
    return response.json()


@mcp.tool(
    title="Create order",
    annotations=ToolAnnotations(
        read_only_hint=False,
        destructive_hint=False,
        idempotent_hint=False,
        open_world_hint=False,
    ),
)
def create_order(
    customer: Annotated[str, Field(min_length=1, max_length=80)],
    item: Annotated[str, Field(min_length=1, max_length=80)],
    quantity: Annotated[int, Field(ge=1, le=100)] = 1,
) -> dict[str, Any]:
    """Call POST /orders to create one order. This writes data."""
    response = request(
        "POST",
        "/orders",
        json={"customer": customer, "item": item, "quantity": quantity},
    )
    _raise_for_api_error(response)
    return response.json()


@mcp.resource("health://status", mime_type="application/json")
def health_status() -> str:
    """Current API health payload."""
    return _json(check_health())


@mcp.resource("orders://list", mime_type="application/json")
def orders_list() -> str:
    """Current order list."""
    return _json(list_orders())


@mcp.resource("orders://{order_id}", mime_type="application/json")
def order_resource(order_id: str) -> str:
    """One order by id."""
    return _json(get_order(order_id))


@mcp.prompt(title="Diagnose service health")
def diagnose_health() -> str:
    """Ask the model to check service health and explain the result."""
    return (
        "Call the check_health tool. "
        "If ok is true, say the API is healthy. "
        "If the tool fails, say the API is unreachable and what to check next."
    )


@mcp.prompt(title="Review orders")
def review_orders(
    customer: Annotated[str, Field(description="Customer name to focus on.")] = "",
) -> str:
    """Ask the model to list orders and summarise them."""
    if customer:
        return (
            f"Call list_orders, keep only orders for customer {customer!r}, "
            "and summarise item counts."
        )
    return "Call list_orders and summarise every order by customer and item."
