from conftest import login
from db import get_db


def test_home_page_returns_200(client):
    response = client.get("/")
    assert response.status_code == 200


def test_menu_page_returns_200(client):
    response = client.get("/menu")
    assert response.status_code == 200


def test_customer_can_place_order_and_is_redirected(client, app):
    login(client, "customer1")

    with app.app_context():
        db = get_db()
        item = db.execute(
            "SELECT id, name FROM items WHERE available = 1 ORDER BY id LIMIT 1"
        ).fetchone()
        customer = db.execute(
            "SELECT id FROM users WHERE username = ?", ("customer1",)
        ).fetchone()

    response = client.post(
        "/order/new",
        data={"item": item["id"], "quantity": 1},
    )

    assert response.status_code == 302

    with app.app_context():
        order = get_db().execute(
            "SELECT items, user_id, status FROM orders "
            "WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (customer["id"],),
        ).fetchone()

    assert order["items"] == item["name"]
    assert order["user_id"] == customer["id"]
    assert order["status"] == "received"


def test_staff_can_open_kitchen(client):
    login(client, "staff")

    response = client.get("/kitchen")

    assert response.status_code == 200