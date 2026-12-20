import pytest
from werkzeug.security import generate_password_hash
from app import app as flask_app
from db import init_db, get_db


@pytest.fixture
def app(tmp_path):
    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret",
        DATABASE=str(tmp_path / "test.sqlite"),
    )

    with flask_app.app_context():
        init_db()
        db = get_db()

        # Ensure test customer and staff accounts exist with known password
        test_hash = generate_password_hash("test-pass")

        for username, role in [("customer1", "customer"), ("staff", "staff")]:
            existing = db.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()
            if existing is None:
                db.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                    (username, test_hash, role),
                )
            else:
                db.execute(
                    "UPDATE users SET password_hash = ?, role = ? WHERE username = ?",
                    (test_hash, role, username),
                )

        db.commit()
        yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password="test-pass"):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )