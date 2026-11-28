"""User storefront browsing, cart operations and checkout."""

from __future__ import annotations

import reflex as rx

from .. import data
from ..models import CartItem, Product
from .auth import AuthState


class CartState(AuthState):
    """Business logic behind the storefront and cart."""

    catalogue: list[Product] = []
    cart: list[CartItem] = []
    last_order_summary: str = ""

    @rx.var
    def cart_count(self) -> int:
        """Total units sitting in the cart."""
        return sum(item.quantity for item in self.cart)

    @rx.var
    def cart_total(self) -> float:
        """Cost of everything in the cart."""
        return round(sum(item.line_total for item in self.cart), 2)

    @rx.var
    def cart_is_empty(self) -> bool:
        """Whether the cart has no lines."""
        return len(self.cart) == 0

    @rx.event
    def refresh_catalogue(self):
        """Re-read active items from the shared store."""
        self.catalogue = data.list_products(include_archived=False)
        self._resync_cart()

    @rx.event
    def load_store(self):
        """on_load for User routes: guard first, then load data."""
        guard = self.require_user()
        if guard is not None:
            return guard
        self.refresh_catalogue()

    def _resync_cart(self) -> None:
        """Drop cart lines whose product vanished, and refresh availability."""
        active_products = {p.id: p for p in self.catalogue}
        kept: list[CartItem] = []
        for item in self.cart:
            product = active_products.get(item.product_id)
            if product is None:
                continue
            item.name = product.name
            item.price = product.price
            item.available = product.stock
            if item.quantity > item.available:
                item.quantity = item.available
            if item.quantity <= 0:
                continue
            item.line_total = round(item.price * item.quantity, 2)
            kept.append(item)
        self.cart = kept

    def _find(self, product_id: int) -> CartItem | None:
        """The cart line for a product, if present."""
        for item in self.cart:
            if item.product_id == product_id:
                return item
        return None

    @rx.event
    def add_to_cart(self, product_id: int):
        """Add one unit, refusing to exceed available stock."""
        product = data.get_product(product_id)
        if product is None or product.archived:
            self.refresh_catalogue()
            return rx.toast.error("That item is no longer available.")

        existing = self._find(product_id)
        in_cart = existing.quantity if existing is not None else 0
        if in_cart + 1 > product.stock:
            return rx.toast.error(
                f"Only {product.stock} in stock for {product.name}."
            )

        if existing is None:
            self.cart.append(
                CartItem(
                    product_id=product.id,
                    name=product.name,
                    price=product.price,
                    quantity=1,
                    available=product.stock,
                    line_total=round(product.price, 2),
                )
            )
        else:
            existing.quantity += 1
            existing.name = product.name
            existing.price = product.price
            existing.available = product.stock
            existing.line_total = round(existing.price * existing.quantity, 2)
        return rx.toast.success(f"Added {product.name} to cart.")

    @rx.event
    def increment(self, product_id: int):
        """Raise a cart line by one unit, within available stock."""
        return self.add_to_cart(product_id)

    @rx.event
    def decrement(self, product_id: int):
        """Lower a cart line by one unit, removing it at zero."""
        item = self._find(product_id)
        if item is None:
            return
        item.quantity -= 1
        if item.quantity <= 0:
            self.cart = [i for i in self.cart if i.product_id != product_id]
            return rx.toast.info(f"Removed {item.name} from cart.")
        item.line_total = round(item.price * item.quantity, 2)

    @rx.event
    def remove_from_cart(self, product_id: int):
        """Drop a cart line entirely."""
        item = self._find(product_id)
        self.cart = [i for i in self.cart if i.product_id != product_id]
        if item is not None:
            return rx.toast.info(f"Removed {item.name} from cart.")

    @rx.event
    def clear_cart(self):
        """Empty the cart."""
        self.cart = []
        return rx.toast.info("Cart cleared.")

    @rx.event
    def checkout(self):
        """Finalise the order, deduct stock and clear the cart."""
        lines = [(item.product_id, item.quantity) for item in self.cart]
        ok, message, order = data.checkout(self.username, lines)

        if not ok:
            self.refresh_catalogue()
            return rx.toast.error(message)

        self.cart = []
        self.refresh_catalogue()
        self.last_order_summary = (
            f"{message} {order.item_count} item(s) — total PHP {order.total:,.2f}"
            if order is not None
            else message
        )
        return rx.toast.success(self.last_order_summary)

    @rx.event
    def dismiss_confirmation(self):
        """Hide the checkout confirmation banner."""
        self.last_order_summary = ""
