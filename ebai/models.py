"""Plain data models shared across the Ebai app.

Reflex 0.11 dropped ``rx.Base``; state var payloads are plain dataclasses.
Every field is a concrete value (no Python ``@property``) so the frontend can
read it directly inside ``rx.foreach``.
"""

from __future__ import annotations

import dataclasses

# Role names.
ROLE_ADMIN: str = "admin"
ROLE_USER: str = "user"

# Stock tags shown as badges in both views.
STATUS_AUTO: str = "Auto"
STATUS_OUT: str = "Out of Stock"
STATUS_LOW: str = "Low Stock"
STATUS_NORMAL: str = "In Stock"
STATUS_OVER: str = "Overstock"

# Thresholds used when an item is not tagged manually.
LOW_STOCK_THRESHOLD: int = 10
OVERSTOCK_THRESHOLD: int = 100

# Options for the Admin's status dropdown.
STATUS_OPTIONS: list[str] = [STATUS_AUTO, STATUS_LOW, STATUS_OVER]

# Options for Admin inventory status filtering.
STATUS_FILTER_OPTIONS: list[str] = [
    "All",
    STATUS_NORMAL,
    STATUS_LOW,
    STATUS_OVER,
    STATUS_OUT,
]

# Radix badge colour per tag.
STATUS_COLORS: dict[str, str] = {
    STATUS_OUT: "red",
    STATUS_LOW: "orange",
    STATUS_NORMAL: "green",
    STATUS_OVER: "purple",
}

# Recharts hex colour per tag (accessible in both light & dark themes).
STATUS_CHART_COLORS: dict[str, str] = {
    STATUS_NORMAL: "#10b981",
    STATUS_LOW: "#f59e0b",
    STATUS_OVER: "#8b5cf6",
    STATUS_OUT: "#ef4444",
}


def format_currency(amount: float) -> str:
    """Format a monetary amount with thousands separators and two decimals."""
    return f"{amount:,.2f}"


@dataclasses.dataclass
class Account:
    """A login account."""

    username: str
    password: str
    role: str


@dataclasses.dataclass
class Product:
    """An inventory item."""

    id: int = 0
    name: str = ""
    category: str = ""
    price: float = 0.0
    price_display: str = "0.00"
    stock: int = 0
    archived: bool = False
    image_url: str = ""
    # "Auto" means derive the tag from the stock thresholds.
    manual_status: str = STATUS_AUTO
    # Derived tag, recomputed on every write so the frontend can read it.
    status: str = STATUS_NORMAL
    status_color: str = "green"


@dataclasses.dataclass
class CartItem:
    """One line in a User's shopping cart."""

    product_id: int = 0
    name: str = ""
    price: float = 0.0
    price_display: str = "0.00"
    quantity: int = 0
    available: int = 0
    line_total: float = 0.0
    line_total_display: str = "0.00"
    image_url: str = ""


@dataclasses.dataclass
class Order:
    """A completed checkout, shown in the Admin's order log."""

    id: int = 0
    username: str = ""
    placed_at: str = ""
    item_count: int = 0
    total: float = 0.0
    total_display: str = "0.00"
    summary: str = ""


@dataclasses.dataclass
class ProductSales:
    """Aggregated sales metrics per product for analytics charts."""

    product_id: int = 0
    product_name: str = ""
    units_sold: int = 0
    revenue: float = 0.0
    revenue_display: str = "0.00"


def resolve_status(stock: int, manual_status: str) -> str:
    """The effective stock tag for an item."""
    if manual_status and manual_status != STATUS_AUTO:
        return manual_status
    if stock <= 0:
        return STATUS_OUT
    if stock <= LOW_STOCK_THRESHOLD:
        return STATUS_LOW
    if stock >= OVERSTOCK_THRESHOLD:
        return STATUS_OVER
    return STATUS_NORMAL


def apply_status(product: Product) -> Product:
    """Refresh a product's derived status and formatted price in place."""
    product.status = resolve_status(product.stock, product.manual_status)
    product.status_color = STATUS_COLORS.get(product.status, "gray")
    product.price_display = format_currency(product.price)
    return product
