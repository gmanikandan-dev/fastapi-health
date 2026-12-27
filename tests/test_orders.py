from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_and_read_order() -> None:
    create_response = client.post(
        "/orders",
        json={"customer": "Acme", "item": "widget", "quantity": 2},
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["id"] == "1"
    assert created["customer"] == "Acme"
    assert created["status"] == "created"

    list_response = client.get("/orders")
    assert list_response.status_code == 200
    assert list_response.json() == [created]

    get_response = client.get("/orders/1")
    assert get_response.status_code == 200
    assert get_response.json() == created


def test_missing_order_returns_404() -> None:
    response = client.get("/orders/missing")

    assert response.status_code == 404
