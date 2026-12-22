from uuid import uuid4

import pytest


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version(client):
    assert client.get("/version").json() == {"commit": "abc1234", "environment": "test"}


def test_index_has_security_headers(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"


def test_create_and_read_order(client):
    created = client.post("/orders", json={"item": " Keyboard ", "quantity": 2})
    assert created.status_code == 201
    order = created.json()
    assert order["item"] == "Keyboard"
    assert client.get(f"/orders/{order['id']}").json() == order


def test_orders_are_listed_newest_first(client):
    assert client.get("/orders").json() == []
    for item in ("first", "second"):
        client.post("/orders", json={"item": item, "quantity": 1})
    assert [order["item"] for order in client.get("/orders").json()] == ["second", "first"]


@pytest.mark.parametrize(
    "body",
    [
        {"item": "", "quantity": 1},
        {"item": "   ", "quantity": 1},
        {"item": "Mouse", "quantity": 0},
        {"item": "x" * 101, "quantity": 1},
        {"item": "Mouse"},
    ],
)
def test_invalid_order_is_rejected(client, body):
    assert client.post("/orders", json=body).status_code == 422


def test_unknown_order(client):
    assert client.get(f"/orders/{uuid4()}").status_code == 404
    assert client.get("/orders/not-a-uuid").status_code == 422


@pytest.mark.parametrize("path", ["/chaos/error", "/chaos/slow"])
def test_chaos_is_off_by_default(client, path):
    assert client.get(path).status_code == 404


def test_chaos_when_enabled(make_client):
    client = make_client(chaos_enabled=True)
    assert client.get("/chaos/error").status_code == 500
    assert client.get("/chaos/slow", params={"seconds": 0}).json() == {"slept": 0}
    assert client.get("/chaos/slow", params={"seconds": 31}).status_code == 422
