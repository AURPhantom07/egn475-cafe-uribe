# Alejandro Uribe

# Importing from Flask
import os
import re
import db
from db import get_db
from flask import Flask, render_template, abort, flash, redirect, request, url_for

# Creating the Flask application object
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")

app.config["DATABASE"] = os.path.join(app.instance_path, "cafe.sqlite")
os.makedirs(app.instance_path, exist_ok=True)
db.init_app(app)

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

@app.route("/menu")
def menu():
    items = get_db().execute(
        "SELECT id, name, category, price_cents FROM items WHERE available = 1 ORDER BY name"
    ).fetchall()
    return render_template("menu.html", items=items)

@app.route("/admin/menu/new", methods=["GET", "POST"])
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

@app.route("/order/new")
def new_order():
    items = get_db().execute(
        "SELECT id, name, category, price_cents FROM items ORDER BY name"
    ).fetchall()
    return render_template("order_new.html", items=items)

@app.route("/kitchen")
def kitchen():
    orders = get_db().execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return render_template("kitchen.html", orders=orders)

@app.route("/order/<int:order_id>/next", methods=["POST"])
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
def order_history():
    return render_template("orders.html", history=SAMPLE_HISTORY)

if __name__ == "__main__":
    app.run(debug=True)