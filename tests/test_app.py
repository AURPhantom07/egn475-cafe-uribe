from conftest import login
from db import get_db
from werkzeug.security import check_password_hash


def test_home_page_returns_200(client):
    response = client.get("/")
    assert response.status_code == 200


def test_menu_page_returns_200(client):
    response = client.get("/menu")
    assert response.status_code == 200


def test_registration_saves_customer_and_redirects_to_login(client, app):
    response = client.post(
        "/register",
        data={"username": "new_customer", "password": "valid-pass-123"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with app.app_context():
        user = get_db().execute(
            "SELECT username, password_hash, role FROM users WHERE username = ?",
            ("new_customer",),
        ).fetchone()

    assert user["username"] == "new_customer"
    assert check_password_hash(user["password_hash"], "valid-pass-123")
    assert user["role"] == "customer"


def test_registration_handles_duplicate_username(client):
    response = client.post(
        "/register",
        data={"username": "customer1", "password": "valid-pass-123"},
    )

    assert response.status_code == 200
    assert b"That username is taken" in response.data


def test_registration_rejects_empty_or_whitespace_credentials(client, app):
    invalid_credentials = [
        (
            {"username": "   ", "password": "valid-pass-123"},
            400,
            b"Username may only contain letters, numbers, and underscores",
        ),
        ({"username": "new_user", "password": "        "}, 200, b"Enter a username"),
        ({"username": "new_user", "password": "short"}, 200, b"Enter a username"),
        ({"username": "new_user"}, 200, b"Enter a username"),
    ]

    for credentials, status, message in invalid_credentials:
        response = client.post("/register", data=credentials)

        assert response.status_code == status
        assert message in response.data

    with app.app_context():
        user = get_db().execute(
            "SELECT id FROM users WHERE username = ?", ("new_user",)
        ).fetchone()

    assert user is None


def test_registration_rejects_username_with_markup(client, app):
    response = client.post(
        "/register",
        data={"username": "<b>hello</b>", "password": "valid-pass-123"},
    )

    assert response.status_code == 400
    assert b"Username may only contain letters, numbers, and underscores" in response.data

    with app.app_context():
        user = get_db().execute(
            "SELECT id FROM users WHERE username = ?", ("<b>hello</b>",)
        ).fetchone()

    assert user is None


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


def test_order_rejects_quantities_outside_allowed_range(client, app):
    login(client, "customer1")

    with app.app_context():
        db = get_db()
        item = db.execute(
            "SELECT id FROM items WHERE available = 1 ORDER BY id LIMIT 1"
        ).fetchone()
        order_count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

    for quantity in (None, "0", "21", "600", "invalid"):
        data = {"item": item["id"]}
        if quantity is not None:
            data["quantity"] = quantity
        response = client.post("/order/new", data=data)

        assert response.status_code == 200
        assert b"Quantity must be between 1 and 20." in response.data

    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM orders").fetchone()[0] == order_count


def test_order_rejects_unavailable_item_without_saving(client, app):
    login(client, "customer1")

    with app.app_context():
        db = get_db()
        item = db.execute("SELECT id FROM items ORDER BY id LIMIT 1").fetchone()
        db.execute("UPDATE items SET available = 0 WHERE id = ?", (item["id"],))
        db.commit()
        order_count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

    response = client.post(
        "/order/new", data={"item": item["id"], "quantity": "1"}
    )

    assert response.status_code == 200
    assert b"That item is not available." in response.data

    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM orders").fetchone()[0] == order_count


def test_staff_can_open_kitchen(client):
    login(client, "staff")

    response = client.get("/kitchen")

    assert response.status_code == 200