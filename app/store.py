from app.models import Order, OrderCreate

_orders: dict[str, Order] = {}
_next_id = 1


def reset_store() -> None:
    global _next_id
    _orders.clear()
    _next_id = 1


def list_orders() -> list[Order]:
    return list(_orders.values())


def get_order(order_id: str) -> Order | None:
    return _orders.get(order_id)


def create_order(payload: OrderCreate) -> Order:
    global _next_id
    order = Order(id=str(_next_id), **payload.model_dump())
    _orders[order.id] = order
    _next_id += 1
    return order
