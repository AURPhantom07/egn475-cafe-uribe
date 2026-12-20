DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS history;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS items;

PRAGMA foreign_keys = ON;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('customer', 'staff'))
);

CREATE TABLE items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    available INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    items TEXT NOT NULL,
    status TEXT NOT NULL,
    color TEXT NOT NULL,
    user_id INTEGER REFERENCES users (id)
);

CREATE TABLE history (
    id INTEGER PRIMARY KEY REFERENCES orders(id),
    date TEXT NOT NULL,
    total_cents INTEGER NOT NULL CHECK (total_cents >= 0)
);

-- Let the DB handle the IDs for items
INSERT INTO items (name, category, price_cents) VALUES
    ('Café con leche', 'Drinks', 350),
    ('Coffee', 'Drinks', 300),
    ('Tea', 'Drinks', 200),
    ('Cookies', 'Bakery', 150),
    ('Bread', 'Bakery', 250),
    ('Cuban Sandwich', 'Food', 750);

INSERT INTO users (id, username, password_hash, role) VALUES
    (1, 'customer1', 'placeholder', 'customer');

INSERT INTO orders (items, status, color, user_id) VALUES
    ('Coffee, Bread', 'ready', '#2e7d32', 1),          -- Dark green
    ('Cookies x3', 'preparing', '#1565c0', 1),         -- Dark blue
    ('Tea x2', 'received', '#616161', 1),              -- Medium grey
    ('Coffee', 'picked up', '#424242', 1);             -- Dark grey

INSERT INTO history (id, date, total_cents) VALUES
    (1, '2023-10-25', 450),
    (2, '2023-10-24', 1200),
    (3, '2023-10-22', 300);