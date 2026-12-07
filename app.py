# Alejandro Uribe

# Importing from Flask
import os
import db
from db import get_db
from flask import Flask, render_template, abort, redirect, request, url_for

# Creating the Flask application object
app = Flask(__name__)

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

# --- ROUTES ---
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/menu")
def menu():
    items = get_db().execute(
        "SELECT id, name, category, price_cents FROM items ORDER BY name"
    ).fetchall()
    return render_template("menu.html", items=items)

@app.route("/admin/menu/new", methods=["GET", "POST"])
def add_item():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        price = request.form.get("price", "0")

        if not name:
            return "Name cannot be empty"

        price_cents = int(float(price) * 100)
        db = get_db()
        db.execute(
            "INSERT INTO items (name, category, price_cents, available) VALUES (?, ?, ?, 1)",
            (name, category, price_cents),
        )
        db.commit()
        return redirect(url_for("menu"))

    return render_template("add_item.html")

@app.route("/menu/<int:item_id>")
def item_detail(item_id):
    item = get_db().execute(
        "SELECT * FROM items WHERE id = ?", (item_id,)
    ).fetchone()
    if item is None:
        abort(404)
    return render_template("item.html", item=item)

@app.route("/order/new")
def new_order():
    items = get_db().execute(
        "SELECT id, name, category, price_cents FROM items ORDER BY name"
    ).fetchall()
    return render_template("order_new.html", items=items)

@app.route("/kitchen")
def kitchen():
    return render_template("kitchen.html", orders=SAMPLE_ORDERS)

@app.route("/orders")
def order_history():
    return render_template("orders.html", history=SAMPLE_HISTORY)

if __name__ == "__main__":
    app.run(debug=True)