"""SQLite database layer: schema, seed data, and query helpers."""

import json
import sqlite3

DB_PATH = "shop.db"

# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Schema & seed
# ---------------------------------------------------------------------------

PRODUCTS = [
    # Footwear
    (1,  "Classic White Sneakers", "Footwear",    49.99, "Timeless white canvas sneakers perfect for everyday wear.",
     '["38","39","40","41","42","43","44"]', '["White","Black","Grey"]', "Canvas", 1),
    (2,  "Running Shoes Pro",      "Footwear",    89.99, "Lightweight performance running shoes with cushioned sole.",
     '["38","39","40","41","42","43","44"]', '["Black","Blue","Red"]',   "Mesh",   1),
    (3,  "Leather Ankle Boots",    "Footwear",   129.99, "Classic leather ankle boots with side zipper.",
     '["36","37","38","39","40","41"]',       '["Black","Brown","Tan"]', "Leather", 1),
    (4,  "Casual Flip Flops",      "Footwear",    19.99, "Comfortable rubber flip flops for beach and leisure.",
     '["S","M","L","XL"]',                   '["Blue","Red","Black","White"]', "Rubber", 1),
    # Tops
    (5,  "Cotton Polo Shirt",      "Tops",        29.99, "Breathable cotton polo shirt with ribbed collar.",
     '["XS","S","M","L","XL","XXL"]',        '["White","Navy","Black","Green"]', "Cotton", 1),
    (6,  "Graphic Tee",            "Tops",        19.99, "Casual graphic print t-shirt made from soft cotton.",
     '["XS","S","M","L","XL","XXL"]',        '["White","Black","Grey","Red"]',   "Cotton", 1),
    (7,  "Formal Oxford Shirt",    "Tops",        54.99, "Crisp formal Oxford shirt suitable for office and events.",
     '["XS","S","M","L","XL","XXL"]',        '["White","Blue","Pink","Grey"]',   "Cotton", 1),
    (8,  "Oversized Hoodie",       "Tops",        49.99, "Cozy oversized hoodie with kangaroo pocket and drawstring hood.",
     '["S","M","L","XL","XXL"]',             '["Grey","Black","Navy","Beige"]',  "Cotton Blend", 1),
    # Bottoms
    (9,  "Slim Fit Blue Jeans",    "Bottoms",     59.99, "Classic slim fit jeans in medium blue wash denim.",
     '["28","30","32","34","36","38"]',       '["Blue","Black","Grey"]',          "Denim", 1),
    (10, "Cargo Pants",            "Bottoms",     44.99, "Durable multi-pocket cargo pants for utility and style.",
     '["28","30","32","34","36","38"]',       '["Khaki","Black","Olive"]',        "Cotton", 1),
    # Outerwear
    (11, "Leather Biker Jacket",   "Outerwear",  199.99, "Edgy genuine leather biker jacket with metal zippers.",
     '["XS","S","M","L","XL"]',              '["Black","Brown"]',                "Leather", 1),
    (12, "Winter Puffer Coat",     "Outerwear",  149.99, "Warm insulated puffer coat for cold winter days.",
     '["XS","S","M","L","XL","XXL"]',        '["Black","Navy","Red","Beige"]',   "Polyester", 1),
    (13, "Denim Jacket",           "Outerwear",   79.99, "Classic denim jacket with button front and chest pockets.",
     '["XS","S","M","L","XL","XXL"]',        '["Blue","Black","White"]',         "Denim", 1),
    (14, "Trench Coat",            "Outerwear",  179.99, "Elegant double-breasted trench coat with belt.",
     '["XS","S","M","L","XL"]',              '["Beige","Black","Navy"]',         "Polyester Blend", 1),
    (15, "Rain Jacket",            "Outerwear",   89.99, "Waterproof lightweight rain jacket with hood.",
     '["XS","S","M","L","XL","XXL"]',        '["Yellow","Black","Blue","Green"]',"Nylon", 1),
    # Dresses
    (16, "Summer Floral Dress",    "Dresses",     39.99, "Light and breezy floral print dress for warm days.",
     '["XS","S","M","L","XL"]',              '["Floral","Pink","Blue"]',         "Chiffon", 1),
    (17, "Evening Gown",           "Dresses",    249.99, "Elegant floor-length evening gown for formal occasions.",
     '["XS","S","M","L","XL"]',              '["Black","Red","Navy","Gold"]',    "Satin", 1),
    (18, "Party Mini Dress",       "Dresses",     59.99, "Trendy mini dress perfect for parties and nights out.",
     '["XS","S","M","L","XL"]',              '["Black","Red","Silver","Pink"]',  "Polyester", 1),
    # Accessories
    (19, "Leather Tote Bag",       "Accessories", 99.99, "Spacious genuine leather tote bag with internal pockets.",
     '["One Size"]',                         '["Black","Brown","Tan","White"]',  "Leather", 1),
    (20, "Canvas Backpack",        "Accessories", 34.99, "Lightweight canvas backpack with laptop sleeve and multiple compartments.",
     '["One Size"]',                         '["Navy","Black","Grey","Olive"]',  "Canvas", 1),
]


def init_db() -> None:
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY,
            name        TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            price       REAL    NOT NULL,
            description TEXT,
            sizes       TEXT,   -- JSON array
            colors      TEXT,   -- JSON array
            material    TEXT,
            in_stock    INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT    NOT NULL,
            product_id  INTEGER NOT NULL REFERENCES products(id),
            quantity    INTEGER NOT NULL DEFAULT 1,
            UNIQUE(session_id, product_id)
        );
    """)

    # Seed products (INSERT OR IGNORE so re-runs are safe)
    conn.executemany(
        """INSERT OR IGNORE INTO products
           (id, name, category, price, description, sizes, colors, material, in_stock)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        PRODUCTS,
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Product queries
# ---------------------------------------------------------------------------

def search_products(
    terms: list | None = None,
    category: str | None = None,
    colors: list | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    product_ids: list | None = None,
) -> list[dict]:
    conn = get_connection()
    query = "SELECT * FROM products WHERE in_stock = 1"
    params: list = []

    # Restrict to a specific set of IDs (for re-filtering last results)
    if product_ids is not None:
        if not product_ids:
            conn.close()
            return []
        placeholders = ",".join("?" * len(product_ids))
        query += f" AND id IN ({placeholders})"
        params.extend(product_ids)

    # Category filter (exact match)
    if category:
        query += " AND category = ?"
        params.append(category)
    elif terms:
        # Term search only when no category was identified
        conditions = []
        for term in terms:
            conditions.append("(LOWER(name) LIKE ? OR LOWER(description) LIKE ?)")
            params.extend([f"%{term.lower()}%", f"%{term.lower()}%"])
        query += " AND (" + " OR ".join(conditions) + ")"

    # Color filter (JSON column contains color string)
    if colors:
        color_conds = []
        for color in colors:
            color_conds.append("LOWER(colors) LIKE ?")
            params.append(f"%{color.lower()}%")
        query += " AND (" + " OR ".join(color_conds) + ")"

    # Price filters
    if min_price is not None:
        query += " AND price >= ?"
        params.append(min_price)
    if max_price is not None:
        query += " AND price <= ?"
        params.append(max_price)

    query += " ORDER BY price ASC"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_product(product_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# Cart queries
# ---------------------------------------------------------------------------

def get_cart(session_id: str) -> dict:
    conn = get_connection()
    rows = conn.execute(
        """SELECT ci.product_id, ci.quantity,
                  p.name, p.price, p.category,
                  ci.quantity * p.price AS subtotal
           FROM cart_items ci
           JOIN products p ON p.id = ci.product_id
           WHERE ci.session_id = ?
           ORDER BY ci.id ASC""",
        (session_id,),
    ).fetchall()
    conn.close()

    items = [dict(r) for r in rows]
    total = sum(item["subtotal"] for item in items)
    return {"items": items, "total": total}


def add_to_cart(session_id: str, product_id: int, quantity: int = 1) -> None:
    conn = get_connection()
    conn.execute(
        """INSERT INTO cart_items (session_id, product_id, quantity)
           VALUES (?, ?, ?)
           ON CONFLICT(session_id, product_id)
           DO UPDATE SET quantity = quantity + excluded.quantity""",
        (session_id, product_id, quantity),
    )
    conn.commit()
    conn.close()


def remove_from_cart(session_id: str, product_id: int) -> None:
    conn = get_connection()
    conn.execute(
        "DELETE FROM cart_items WHERE session_id = ? AND product_id = ?",
        (session_id, product_id),
    )
    conn.commit()
    conn.close()


def clear_cart(session_id: str) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM cart_items WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()


def get_cart_count(session_id: str) -> int:
    conn = get_connection()
    row = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM cart_items WHERE session_id = ?",
        (session_id,),
    ).fetchone()
    conn.close()
    return row[0] if row else 0
