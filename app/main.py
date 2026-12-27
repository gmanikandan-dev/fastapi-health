from fastapi import FastAPI, HTTPException

from app.models import Order, OrderCreate
from app.store import create_order, get_order, list_orders

app = FastAPI(title="Health and Orders API")


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.get("/orders")
def read_orders() -> list[Order]:
    return list_orders()


@app.get("/orders/{order_id}")
def read_order(order_id: str) -> Order:
    order = get_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} was not found")
    return order


@app.post("/orders", status_code=201)
def write_order(payload: OrderCreate) -> Order:
    return create_order(payload)
