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

# Badge colour per tag.
STATUS_COLORS: dict[str, str] = {
    STATUS_OUT: "red",
    STATUS_LOW: "orange",
    STATUS_NORMAL: "green",
    STATUS_OVER: "purple",
}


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
    quantity: int = 0
    available: int = 0
    line_total: float = 0.0
    image_url: str = ""


@dataclasses.dataclass
class Order:
    """A completed checkout, shown in the Admin's order log."""

    id: int = 0
    username: str = ""
    placed_at: str = ""
    item_count: int = 0
    total: float = 0.0
    summary: str = ""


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
    """Refresh a product's derived status fields in place."""
    product.status = resolve_status(product.stock, product.manual_status)
    product.status_color = STATUS_COLORS.get(product.status, "gray")
    return product
