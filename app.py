# Alejandro Uribe

# Importing from Flask
from flask import Flask, render_template, abort

# Creating the Flask application object
app = Flask(__name__)

# --- SAMPLE DATA ---
SAMPLE_ITEMS = [
    {"id": 1, "name": "Café con leche", "category": "Drinks", "price_cents": 350},
    {"id": 2, "name": "Coffee", "category": "Drinks", "price_cents": 300},
    {"id": 3, "name": "Tea", "category": "Drinks", "price_cents": 200},
    {"id": 4, "name": "Cookies", "category": "Bakery", "price_cents": 150},
    {"id": 5, "name": "Bread", "category": "Bakery", "price_cents": 250},
    {"id": 6, "name": "Cuban Sandwich", "category": "Food", "price_cents": 750},
]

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
    return render_template("menu.html", items=SAMPLE_ITEMS)

@app.route("/menu/<int:item_id>")
def item_detail(item_id):
    item = next((i for i in SAMPLE_ITEMS if i["id"] == item_id), None)
    if item is None:
        abort(404)
    return render_template("item.html", item=item)

@app.route("/order/new")
def new_order():
    return render_template("order_new.html", items=SAMPLE_ITEMS)

@app.route("/kitchen")
def kitchen():
    return render_template("kitchen.html", orders=SAMPLE_ORDERS)

@app.route("/orders")
def order_history():
    return render_template("orders.html", history=SAMPLE_HISTORY)

if __name__ == "__main__":
    app.run(debug=True)