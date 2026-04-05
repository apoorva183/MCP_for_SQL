import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import random

DB_PATH = str(Path(__file__).parent / "test.db")

USERS = [
    ("Alice Johnson", "alice.johnson@example.com"),
    ("Bob Martinez", "bob.martinez@example.com"),
    ("Carol White", "carol.white@example.com"),
    ("David Lee", "david.lee@example.com"),
    ("Eva Brown", "eva.brown@example.com"),
    ("Frank Davis", "frank.davis@example.com"),
    ("Grace Wilson", "grace.wilson@example.com"),
    ("Henry Taylor", "henry.taylor@example.com"),
    ("Isabel Anderson", "isabel.anderson@example.com"),
    ("Jack Thomas", "jack.thomas@example.com"),
    ("Karen Jackson", "karen.jackson@example.com"),
    ("Liam Harris", "liam.harris@example.com"),
    ("Mia Clark", "mia.clark@example.com"),
    ("Noah Lewis", "noah.lewis@example.com"),
    ("Olivia Robinson", "olivia.robinson@example.com"),
    ("Paul Walker", "paul.walker@example.com"),
    ("Quinn Hall", "quinn.hall@example.com"),
    ("Rachel Allen", "rachel.allen@example.com"),
    ("Sam Young", "sam.young@example.com"),
    ("Tina King", "tina.king@example.com"),
]

# (name, category, price, stock_quantity)
PRODUCT_CATALOG = [
    ("Wireless Headphones",    "Audio",        79.99,  142),
    ("Mechanical Keyboard",    "Peripherals", 129.99,   87),
    ("USB-C Hub",              "Accessories",  49.99,  230),
    ("Monitor Stand",          "Furniture",    39.99,   95),
    ("Webcam HD",              "Peripherals",  89.99,   61),
    ("Desk Lamp",              "Furniture",    29.99,  175),
    ("Mouse Pad XL",           "Accessories",  19.99,  310),
    ("Laptop Stand",           "Furniture",    59.99,  118),
    ("Cable Organizer",        "Accessories",  14.99,  400),
    ("Ergonomic Mouse",        "Peripherals",  69.99,   73),
    ("4K Monitor",             "Displays",    399.99,   34),
    ("Noise-Cancelling Buds",  "Audio",        99.99,   55),
    ("Standing Desk Mat",      "Furniture",    49.99,   88),
    ("Smart Power Strip",      "Accessories",  34.99,  200),
    ("Portable SSD 1TB",       "Storage",     109.99,   47),
    ("Drawing Tablet",         "Peripherals", 149.99,   29),
    ("Green Screen",           "Studio",       79.99,   40),
    ("Ring Light",             "Studio",       59.99,   66),
    ("Docking Station",        "Accessories", 179.99,   22),
    ("Wrist Rest",             "Accessories",  24.99,  250),
    ("Blue-Light Glasses",     "Wellness",     39.99,  130),
    ("Chair Lumbar Support",   "Wellness",     44.99,   92),
    ("Wireless Charger Pad",   "Accessories",  29.99,  185),
    ("HDMI Switch 4-port",     "Accessories",  35.99,  110),
    ("USB Microphone",         "Audio",        89.99,   51),
    ("Thermal Paste",          "Components",    9.99,  500),
    ("PCIe SSD 2TB",           "Storage",     189.99,   18),
    ("RAM 32GB DDR5",          "Components",  149.99,   38),
    ("CPU Cooling Fan",        "Components",   49.99,   75),
    ("Cable Management Rack",  "Furniture",    27.99,  160),
]

TICKET_SUBJECTS = [
    ("Order not received",               "shipping"),
    ("Wrong item delivered",             "shipping"),
    ("Defective product on arrival",     "product"),
    ("Unable to log in",                 "account"),
    ("Billing charged twice",            "billing"),
    ("Request for refund",               "billing"),
    ("Product stopped working",          "product"),
    ("Password reset not received",      "account"),
    ("Tracking number not updating",     "shipping"),
    ("Discount code not applied",        "billing"),
    ("Item missing from order",          "shipping"),
    ("Account locked after failed login","account"),
    ("Request for invoice copy",         "billing"),
    ("Product compatibility question",   "product"),
    ("Delivery address change request",  "shipping"),
    ("Subscription cancellation",        "billing"),
    ("Damaged packaging",                "product"),
    ("Late delivery",                    "shipping"),
    ("Promotional email not received",   "account"),
    ("Return label request",             "billing"),
]

STATUSES   = ["open", "in_progress", "resolved", "closed"]
PRIORITIES = ["low", "medium", "high", "urgent"]

STATUS_WEIGHTS   = [0.30, 0.25, 0.30, 0.15]
PRIORITY_WEIGHTS = [0.25, 0.40, 0.25, 0.10]


def random_date(start_days_ago=365, end_days_ago=0):
    offset = random.randint(end_days_ago, start_days_ago)
    return (datetime.now() - timedelta(days=offset)).strftime("%Y-%m-%d %H:%M:%S")


def weighted_choice(options, weights):
    r = random.random()
    cumulative = 0.0
    for option, weight in zip(options, weights):
        cumulative += weight
        if r < cumulative:
            return option
    return options[-1]


conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cur = conn.cursor()

cur.executescript("""
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS support_tickets;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL UNIQUE,
    created_at TEXT    NOT NULL
);

CREATE TABLE products (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    category       TEXT    NOT NULL,
    price          REAL    NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT    NOT NULL
);

CREATE TABLE orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    product    TEXT    NOT NULL,
    amount     REAL    NOT NULL,
    created_at TEXT    NOT NULL
);

CREATE TABLE order_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL DEFAULT 1,
    unit_price REAL    NOT NULL
);

CREATE TABLE support_tickets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    subject    TEXT    NOT NULL,
    status     TEXT    NOT NULL DEFAULT 'open',
    priority   TEXT    NOT NULL DEFAULT 'medium',
    created_at TEXT    NOT NULL
);
""")

random.seed(42)

# --- users ---
for name, email in USERS:
    cur.execute(
        "INSERT INTO users (name, email, created_at) VALUES (?, ?, ?)",
        (name, email, random_date(start_days_ago=730, end_days_ago=180)),
    )

# --- products ---
for name, category, price, stock in PRODUCT_CATALOG:
    cur.execute(
        "INSERT INTO products (name, category, price, stock_quantity, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, category, price, stock, random_date(start_days_ago=900, end_days_ago=300)),
    )

num_products = len(PRODUCT_CATALOG)

# --- orders (keep the original 20 + add 10 more for variety) ---
for _ in range(30):
    user_id = random.randint(1, len(USERS))
    prod_idx = random.randint(0, num_products - 1)
    prod_name, _, base_price, _ = PRODUCT_CATALOG[prod_idx]
    amount = round(base_price * random.uniform(0.95, 1.05) * random.randint(1, 3), 2)
    cur.execute(
        "INSERT INTO orders (user_id, product, amount, created_at) VALUES (?, ?, ?, ?)",
        (user_id, prod_name, amount, random_date()),
    )

# --- order_items (1–3 line items per order, referencing real product ids) ---
cur.execute("SELECT id FROM orders")
order_ids = [row[0] for row in cur.fetchall()]

order_items_count = 0
for order_id in order_ids:
    num_items = random.randint(1, 3)
    chosen_products = random.sample(range(1, num_products + 1), k=min(num_items, num_products))
    for product_id in chosen_products:
        _, _, base_price, _ = PRODUCT_CATALOG[product_id - 1]
        unit_price = round(base_price * random.uniform(0.95, 1.05), 2)
        quantity = random.randint(1, 4)
        cur.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            (order_id, product_id, quantity, unit_price),
        )
        order_items_count += 1

# --- support_tickets (at least 30) ---
num_tickets = 35
for _ in range(num_tickets):
    user_id = random.randint(1, len(USERS))
    subject, _ = random.choice(TICKET_SUBJECTS)
    status   = weighted_choice(STATUSES, STATUS_WEIGHTS)
    priority = weighted_choice(PRIORITIES, PRIORITY_WEIGHTS)
    cur.execute(
        "INSERT INTO support_tickets (user_id, subject, status, priority, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, subject, status, priority, random_date(start_days_ago=180)),
    )

conn.commit()

# --- row counts ---
counts = {}
for table in ("users", "products", "orders", "order_items", "support_tickets"):
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    counts[table] = cur.fetchone()[0]

conn.close()

print(f"Database seeded successfully at {DB_PATH}")
for table, n in counts.items():
    print(f"  - {table}: {n} rows")
