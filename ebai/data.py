"""SQLite-backed product, order, and analytics storage for Ebai."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Iterator

from .models import (
    Order,
    Product,
    ProductSales,
    STATUS_AUTO,
    apply_status,
    format_currency,
)

DB_PATH = Path(
    os.environ.get("EBAI_DB_PATH", Path(__file__).resolve().parent.parent / "ebai.db")
)

SEEDED_IMAGES: dict[str, str] = {
    "Wireless Mouse": "/products/wireless-mouse.jpg",
    "Mechanical Keyboard": "/products/mechanical-keyboard.jpg",
    "27in Monitor": "/products/monitor-27in.jpg",
    "USB-C Hub": "/products/usbc-hub.jpg",
    "Laptop Stand": "/products/laptop-stand.jpg",
}


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute("PRAGMA synchronous = NORMAL")
    connection.execute("PRAGMA temp_store = MEMORY")
    try:
        yield connection
    finally:
        connection.close()


def _cents(price: float) -> int:
    """Store money as integer cents."""
    try:
        value = Decimal(str(price))
        if not value.is_finite() or value < 0:
            raise ValueError("Price must be a non-negative finite number.")
        return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation as exc:
        raise ValueError("Price must be a number.") from exc


def _product(row: sqlite3.Row) -> Product:
    return apply_status(
        Product(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            price=row["price_cents"] / 100,
            stock=row["stock"],
            archived=bool(row["archived"]),
            image_url=row["image_url"],
            manual_status=row["manual_status"],
        )
    )


def _order(row: sqlite3.Row) -> Order:
    total = row["total_cents"] / 100
    return Order(
        id=row["id"],
        username=row["username"],
        placed_at=row["placed_at"],
        item_count=row["item_count"],
        total=total,
        total_display=format_currency(total),
        summary=row["summary"],
    )


def _bump_revision(connection: sqlite3.Connection) -> None:
    """Increment the monotonic database revision inside an active transaction."""
    connection.execute(
        "INSERT INTO app_meta (key, value) VALUES ('revision', '1') "
        "ON CONFLICT(key) DO UPDATE SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT)"
    )


def _read_revision(connection: sqlite3.Connection) -> int:
    row = connection.execute(
        "SELECT value FROM app_meta WHERE key = 'revision'"
    ).fetchone()
    if row is None:
        return 0
    try:
        return int(row["value"])
    except (TypeError, ValueError):
        return 0


def _initialize() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connection() as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
                stock INTEGER NOT NULL CHECK (stock >= 0),
                archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
                image_url TEXT NOT NULL DEFAULT '',
                manual_status TEXT NOT NULL DEFAULT 'Auto'
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                placed_at TEXT NOT NULL,
                item_count INTEGER NOT NULL,
                total_cents INTEGER NOT NULL,
                summary TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(id),
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                unit_price_cents INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0)
            );
            CREATE TABLE IF NOT EXISTS app_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_products_archived ON products(archived);
            CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
            CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id);
            CREATE INDEX IF NOT EXISTS idx_order_items_product_id ON order_items(product_id);
        """
        )
        connection.execute("BEGIN IMMEDIATE")
        with connection:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(products)").fetchall()
            }
            if "image_url" not in columns:
                connection.execute(
                    "ALTER TABLE products ADD COLUMN image_url TEXT NOT NULL DEFAULT ''"
                )

            seeded = connection.execute(
                "SELECT 1 FROM app_meta WHERE key = 'seeded'"
            ).fetchone()
            if seeded is None:
                starting = [
                    ("Wireless Mouse", "Accessories", 79900, 45),
                    ("Mechanical Keyboard", "Accessories", 249950, 8),
                    ("27in Monitor", "Displays", 1199900, 120),
                    ("USB-C Hub", "Accessories", 125000, 0),
                    ("Laptop Stand", "Furniture", 95075, 30),
                ]
                connection.executemany(
                    "INSERT INTO products (name, category, price_cents, stock, image_url, manual_status) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    [
                        (
                            name,
                            category,
                            price,
                            stock,
                            SEEDED_IMAGES.get(name, ""),
                            STATUS_AUTO,
                        )
                        for name, category, price, stock in starting
                    ],
                )
                connection.execute(
                    "INSERT INTO app_meta (key, value) VALUES ('seeded', 'yes')"
                )
                connection.execute(
                    "INSERT OR IGNORE INTO app_meta (key, value) VALUES ('revision', '1')"
                )
            else:
                connection.executemany(
                    "UPDATE products SET image_url = ? WHERE name = ? AND image_url = ''",
                    [(img, name) for name, img in SEEDED_IMAGES.items()],
                )
                connection.execute(
                    "INSERT OR IGNORE INTO app_meta (key, value) VALUES ('revision', '1')"
                )


_initialize()


def get_revision() -> int:
    """Return the current monotonic DB write revision."""
    with _connection() as connection:
        return _read_revision(connection)


def list_products(include_archived: bool = True) -> list[Product]:
    query = "SELECT * FROM products"
    if not include_archived:
        query += " WHERE archived = 0"
    with _connection() as connection:
        return [_product(row) for row in connection.execute(query + " ORDER BY id")]


def get_product(product_id: int) -> Product | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        return _product(row) if row is not None else None


def add_product(
    name: str,
    category: str,
    price: float,
    stock: int,
    manual_status: str = STATUS_AUTO,
    image_url: str = "",
) -> Product:
    with _connection() as connection:
        with connection:
            cursor = connection.execute(
                "INSERT INTO products (name, category, price_cents, stock, image_url, manual_status) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (name, category, _cents(price), stock, image_url, manual_status),
            )
            _bump_revision(connection)
            row = connection.execute(
                "SELECT * FROM products WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
            return _product(row)


def update_product(
    product_id: int,
    name: str,
    category: str,
    price: float,
    stock: int,
    manual_status: str,
    image_url: str = "",
) -> bool:
    with _connection() as connection:
        with connection:
            cursor = connection.execute(
                "UPDATE products SET name = ?, category = ?, price_cents = ?, "
                "stock = ?, image_url = ?, manual_status = ? WHERE id = ?",
                (
                    name,
                    category,
                    _cents(price),
                    stock,
                    image_url,
                    manual_status,
                    product_id,
                ),
            )
            if cursor.rowcount > 0:
                _bump_revision(connection)
            return cursor.rowcount > 0


def set_manual_status(product_id: int, manual_status: str) -> bool:
    with _connection() as connection:
        with connection:
            cursor = connection.execute(
                "UPDATE products SET manual_status = ? WHERE id = ?",
                (manual_status, product_id),
            )
            if cursor.rowcount > 0:
                _bump_revision(connection)
            return cursor.rowcount > 0


def set_archived(product_id: int, archived: bool) -> bool:
    with _connection() as connection:
        with connection:
            cursor = connection.execute(
                "UPDATE products SET archived = ? WHERE id = ?",
                (int(archived), product_id),
            )
            if cursor.rowcount > 0:
                _bump_revision(connection)
            return cursor.rowcount > 0


def delete_product(product_id: int) -> bool:
    with _connection() as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM products WHERE id = ?", (product_id,)
            )
            if cursor.rowcount > 0:
                _bump_revision(connection)
            return cursor.rowcount > 0


def available_stock(product_id: int) -> int:
    with _connection() as connection:
        row = connection.execute(
            "SELECT stock FROM products WHERE id = ? AND archived = 0",
            (product_id,),
        ).fetchone()
        return row["stock"] if row is not None else 0


def checkout(
    username: str, lines: list[tuple[int, int]]
) -> tuple[bool, str, Order | None]:
    """Deduct stock and record an order in one write transaction."""
    if not lines:
        return False, "Your cart is empty.", None

    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        try:
            quantities: dict[int, int] = {}
            for product_id, quantity in lines:
                if quantity <= 0:
                    connection.rollback()
                    return False, "Invalid item quantity.", None
                quantities[product_id] = quantities.get(product_id, 0) + quantity

            products: list[tuple[sqlite3.Row, int]] = []
            for product_id, quantity in quantities.items():
                row = connection.execute(
                    "SELECT * FROM products WHERE id = ?", (product_id,)
                ).fetchone()
                if row is None or row["archived"]:
                    connection.rollback()
                    return False, "An item in your cart is no longer available.", None
                if quantity > row["stock"]:
                    connection.rollback()
                    return False, f"Only {row['stock']} left of {row['name']}.", None
                products.append((row, quantity))

            total_cents = sum(
                row["price_cents"] * quantity for row, quantity in products
            )
            item_count = sum(quantity for _, quantity in products)
            summary = ", ".join(
                f"{row['name']} x{quantity}" for row, quantity in products
            )
            placed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor = connection.execute(
                "INSERT INTO orders (username, placed_at, item_count, total_cents, summary) "
                "VALUES (?, ?, ?, ?, ?)",
                (username, placed_at, item_count, total_cents, summary),
            )
            order_id = cursor.lastrowid
            for row, quantity in products:
                connection.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?",
                    (quantity, row["id"]),
                )
                connection.execute(
                    "INSERT INTO order_items (order_id, product_id, product_name, "
                    "unit_price_cents, quantity) VALUES (?, ?, ?, ?, ?)",
                    (order_id, row["id"], row["name"], row["price_cents"], quantity),
                )
            _bump_revision(connection)
            connection.commit()
            total = total_cents / 100
            order = Order(
                id=order_id,
                username=username,
                placed_at=placed_at,
                item_count=item_count,
                total=total,
                total_display=format_currency(total),
                summary=summary,
            )
            return True, f"Order #{order.id} placed.", order
        except Exception:
            connection.rollback()
            raise


def list_orders() -> list[Order]:
    with _connection() as connection:
        return [
            _order(row)
            for row in connection.execute("SELECT * FROM orders ORDER BY id DESC")
        ]


def list_product_sales(limit: int = 8) -> list[ProductSales]:
    """Return top-selling products aggregated from order_items."""
    with _connection() as connection:
        rows = connection.execute(
            """
            SELECT
                product_id,
                product_name,
                SUM(quantity) AS units_sold,
                SUM(unit_price_cents * quantity) AS revenue_cents
            FROM order_items
            GROUP BY product_id, product_name
            ORDER BY revenue_cents DESC, units_sold DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        results: list[ProductSales] = []
        for row in rows:
            revenue = row["revenue_cents"] / 100
            results.append(
                ProductSales(
                    product_id=row["product_id"],
                    product_name=row["product_name"],
                    units_sold=row["units_sold"],
                    revenue=revenue,
                    revenue_display=format_currency(revenue),
                )
            )
        return results


def snapshot() -> tuple[list[Product], list[Order], list[ProductSales], int]:
    """Read products, orders, top product sales, and revision in one connection."""
    with _connection() as connection:
        products = [
            _product(row)
            for row in connection.execute("SELECT * FROM products ORDER BY id")
        ]
        orders = [
            _order(row)
            for row in connection.execute("SELECT * FROM orders ORDER BY id DESC")
        ]
        sales_rows = connection.execute(
            """
            SELECT
                product_id,
                product_name,
                SUM(quantity) AS units_sold,
                SUM(unit_price_cents * quantity) AS revenue_cents
            FROM order_items
            GROUP BY product_id, product_name
            ORDER BY revenue_cents DESC, units_sold DESC
            LIMIT 8
            """
        ).fetchall()
        sales = [
            ProductSales(
                product_id=row["product_id"],
                product_name=row["product_name"],
                units_sold=row["units_sold"],
                revenue=row["revenue_cents"] / 100,
                revenue_display=format_currency(row["revenue_cents"] / 100),
            )
            for row in sales_rows
        ]
        revision = _read_revision(connection)
        return products, orders, sales, revision
