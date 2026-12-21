# Alejandro Uribe

# Importing from Flask
import functools
import os
import re
import sqlite3
import db
from db import get_db
from flask import Flask, g, render_template, abort, flash, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

# Creating the Flask application object
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")

app.config["DATABASE"] = os.path.join(app.instance_path, "cafe.sqlite")
os.makedirs(app.instance_path, exist_ok=True)
db.init_app(app)

@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")

    if user_id is None:
        g.user = None
    else:
        g.user = get_db().execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()

@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view

def staff_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None or g.user["role"] != "staff":
            abort(403)
        return view(**kwargs)

    return wrapped_view

# --- SAMPLE DATA ---
SAMPLE_ORDERS = [
    {"id": 101, "items": "Coffee, Bread", "status": "Done", "color": "green"},
    {"id": 102, "items": "Cookies x3", "status": "Preparing order...", "color": "blue"},
    {"id": 103, "items": "Tea x2", "status": "Cancelled", "color": "red"},
    {"id": 104, "items": "Coffee", "status": "Hold", "color": "white"},
]

SAMPLE_HISTORY = [
    {"id": 101, "date": "2023-10-25", "total_cents": 450},
    {"id": 102, "date": "2023-10-24", "total_cents": 1200},
    {"id": 103, "date": "2023-10-22", "total_cents": 300},
]

NEXT_STATUS = {"received": "preparing", "preparing": "ready", "ready": "picked up"}

def validate_item(form):
    errors = []
    name = form.get("name", "").strip()
    category = form.get("category", "")
    price = form.get("price", type=float)

    if not name:
        errors.append("Name is required.")
    elif len(name) > 50:
        errors.append("Name must be 50 characters or fewer.")
    if re.search(r"\btest\b", name, re.IGNORECASE):
        errors.append("Name cannot contain the word 'test'.")

    if not category:
        errors.append("Category is required.")
    elif category not in ("Drinks", "Bakery", "Food"):
        errors.append("Category must be Drinks, Bakery, or Food.")

    if price is None:
        errors.append("Price is required and must be a number.")
    elif price <= 0 or price > 50:
        errors.append("Price must be greater than 0 and at most 50.")

    return errors

# --- ROUTES ---
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password")

        if not re.fullmatch(r"[A-Za-z0-9_]+", username):
            flash("Username may only contain letters, numbers, and underscores")
            return render_template("register.html", username=username), 400

        if not username or not password or len(password) < 8 or password.strip() == "":
            flash("Enter a username and a password of at least 8 non-whitespace characters.")
            return render_template("register.html", username=username)

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), "customer"),
            )
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            flash("That username is taken")
            return render_template("register.html", username=username)

        return redirect(url_for("login"))

    return render_template("register.html", username="")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password")
            return render_template("login.html", username=username)

        session.clear()
        session["user_id"] = user["id"]
        return redirect(url_for("menu"))

    return render_template("login.html", username="")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/menu")
def menu():
    items = get_db().execute(
        "SELECT id, name, category, price_cents FROM items WHERE available = 1 ORDER BY name"
    ).fetchall()
    return render_template("menu.html", items=items)

@app.route("/admin/menu/new", methods=["GET", "POST"])
@login_required
@staff_required
def add_item():
    if request.method == "POST":
        errors = validate_item(request.form)
        if errors:
            return render_template("add_item.html", errors=errors, item=request.form)

        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        price = request.form.get("price", type=float)
        price_cents = round(price * 100)
        db = get_db()
        db.execute(
            "INSERT INTO items (name, category, price_cents, available) VALUES (?, ?, ?, 1)",
            (name, category, price_cents),
        )
        db.commit()
        flash("Item added!")
        return redirect(url_for("menu"))

    return render_template("add_item.html", errors=[], item={})

@app.route("/menu/<int:item_id>")
def item_detail(item_id):
    item = get_db().execute(
        "SELECT * FROM items WHERE id = ?", (item_id,)
    ).fetchone()
    if item is None:
        abort(404)
    return render_template("item.html", item=item)

@app.route("/items/<int:item_id>/delete", methods=["POST"])
@login_required
@staff_required
def delete_item(item_id):
    db = get_db()
    item = db.execute(
        "SELECT * FROM items WHERE id = ?", (item_id,)
    ).fetchone()
    if item is None:
        abort(404)

    db.execute("UPDATE items SET available = 0 WHERE id = ?", (item_id,))
    db.commit()
    flash("Item deleted!")
    return redirect(url_for("menu"))

@app.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
@staff_required
def edit_item(item_id):
    db = get_db()
    item = db.execute(
        "SELECT * FROM items WHERE id = ?", (item_id,)
    ).fetchone()
    if item is None:
        abort(404)

    if request.method == "POST":
        errors = validate_item(request.form)
        if errors:
            return render_template(
                "edit_item.html", errors=errors, item=request.form, item_id=item_id
            )

        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        price = request.form.get("price", type=float)
        price_cents = round(price * 100)
        db.execute(
            "UPDATE items SET name = ?, category = ?, price_cents = ? WHERE id = ?",
            (name, category, price_cents, item_id),
        )
        db.commit()
        flash("Item updated!")
        return redirect(url_for("menu"))

    return render_template("edit_item.html", errors=[], item=item, item_id=item_id)

@app.route("/order/new", methods=["GET", "POST"])
@login_required
def new_order():
    db = get_db()

    def render_order_form():
        items = db.execute(
            "SELECT id, name, category, price_cents FROM items "
            "WHERE available = 1 ORDER BY name"
        ).fetchall()
        return render_template("order_new.html", items=items)

    if request.method == "POST":
        item_id = request.form.get("item", type=int)
        quantity = request.form.get("quantity", type=int)
        if quantity is None or quantity < 1 or quantity > 20:
            flash("Quantity must be between 1 and 20.")
            return render_order_form()
        if item_id is None:
            flash("Select an item.")
            return render_order_form()

        item = db.execute(
            "SELECT name, available FROM items WHERE id = ?", (item_id,)
        ).fetchone()
        if item is None:
            abort(404)
        if not item["available"]:
            flash("That item is not available.")
            return render_order_form()

        order_items = item["name"]
        if quantity > 1:
            order_items = "{} x{}".format(order_items, quantity)

        db.execute(
            "INSERT INTO orders (items, status, color, user_id) VALUES (?, ?, ?, ?)",
            (order_items, "received", "#616161", g.user["id"]),
        )
        db.commit()
        flash("Order placed!")
        return redirect(url_for("order_history"))

    return render_order_form()

@app.route("/kitchen")
@login_required
@staff_required
def kitchen():
    orders = get_db().execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return render_template("kitchen.html", orders=orders)

@app.route("/order/<int:order_id>/next", methods=["POST"])
@login_required
@staff_required
def next_order_status(order_id):
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ?", (order_id,)
    ).fetchone()
    if order is None:
        abort(404)

    current = order["status"].lower()
    next_status = NEXT_STATUS.get(current)
    if next_status is None:
        flash("Order is already finished.")
        return redirect(url_for("kitchen"))

    db.execute("UPDATE orders SET status = ? WHERE id = ?", (next_status, order_id))
    db.commit()
    flash(f"Order moved to {next_status}")
    return redirect(url_for("kitchen"))

@app.route("/orders")
@login_required
def order_history():
    orders = get_db().execute(
        "SELECT * FROM orders WHERE user_id = ? "
        "ORDER BY CASE status "
        "WHEN 'received' THEN 0 "
        "WHEN 'preparing' THEN 1 "
        "WHEN 'ready' THEN 2 "
        "ELSE 3 END, id DESC",
        (g.user["id"],),
    ).fetchall()
    return render_template("orders.html", orders=orders)

if __name__ == "__main__":
    app.run(debug=True)