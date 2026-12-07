DROP TABLE IF EXISTS history;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS items;

PRAGMA foreign_keys = ON;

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
    color TEXT NOT NULL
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

INSERT INTO orders (items, status, color) VALUES
    ('Coffee, Bread', 'Done', 'green'),
    ('Cookies x3', 'Preparing order...', 'blue'),
    ('Tea x2', 'Cancelled', 'red'),
    ('Coffee', 'Hold', 'white');

INSERT INTO history (id, date, total_cents) VALUES
    (1, '2023-10-25', 450),
    (2, '2023-10-24', 1200),
    (3, '2023-10-22', 300);