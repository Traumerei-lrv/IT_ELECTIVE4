"""User storefront browsing, cart operations, and real-time checkout sync."""

from __future__ import annotations

import reflex as rx

from .. import data
from ..models import CartItem, Product, format_currency
from .auth import AuthState
from .store_sync import SHARED_STORE_TOKEN, StoreSyncState


def _make_cart_item(product: Product, quantity: int) -> CartItem:
    """Build an immutable CartItem snapshot with pre-formatted currency labels."""
    line_total = round(product.price * quantity, 2)
    return CartItem(
        product_id=product.id,
        name=product.name,
        price=product.price,
        price_display=format_currency(product.price),
        quantity=quantity,
        available=product.stock,
        line_total=line_total,
        line_total_display=format_currency(line_total),
        image_url=product.image_url,
    )


class CartState(rx.State):
    """Per-user shopping cart, storefront filters, and atomic checkout.

    Isolated from ``StoreSyncState`` so cart edits never bloat shared state.
    Every mutation reassigns ``self.cart`` with fresh ``CartItem`` objects so
    Reflex immediately detects dirty state and updates the UI without refresh.
    """

    cart: list[CartItem] = []
    search_query: str = ""
    search_key: int = 0
    selected_category: str = "All"

    @rx.var(cache=True)
    def cart_count(self) -> int:
        """Total units sitting in the cart."""
        return sum(item.quantity for item in self.cart)

    @rx.var(cache=True)
    def cart_total(self) -> float:
        """Cost of everything in the cart."""
        return round(sum(item.line_total for item in self.cart), 2)

    @rx.var(cache=True)
    def cart_total_display(self) -> str:
        """Formatted cart total for display."""
        return format_currency(self.cart_total)

    @rx.var(cache=True)
    def cart_is_empty(self) -> bool:
        """Whether the cart has no lines."""
        return len(self.cart) == 0

    @rx.var(cache=True)
    def cart_qty_map(self) -> dict[str, int]:
        """Map of product_id (as string) -> quantity currently in cart."""
        return {str(item.product_id): item.quantity for item in self.cart}

    @rx.var(cache=True)
    def search_normalized(self) -> str:
        """Lowercased, trimmed search query for reactive storefront filtering."""
        return self.search_query.strip().lower()

    async def _require_user(self):
        auth = await self.get_state(AuthState)
        return auth.check_user_guard()

    async def _link_and_sync(self, force: bool = False) -> StoreSyncState:
        shared = await self.get_state(StoreSyncState)
        linked = await shared._link_to(SHARED_STORE_TOKEN)
        linked.sync_from_db(force=force)
        return linked

    def _resync_cart_from_products(self, products: list[Product]) -> None:
        """Reconcile cart lines against live active products (immutable update)."""
        active_products = {p.id: p for p in products if not p.archived}
        kept: list[CartItem] = []
        for item in self.cart:
            product = active_products.get(item.product_id)
            if product is None or product.stock <= 0:
                continue
            qty = min(item.quantity, product.stock)
            if qty <= 0:
                continue
            kept.append(_make_cart_item(product, qty))
        self.cart = kept

    @rx.event
    async def load_store(self):
        """on_load for User routes: guard first, link SharedState, resync cart."""
        guard = await self._require_user()
        if guard is not None:
            return guard
        linked = await self._link_and_sync(force=False)
        self._resync_cart_from_products(linked.products)

    @rx.event
    async def refresh_catalogue(self):
        """Force-sync the shared catalogue and reconcile the active cart."""
        guard = await self._require_user()
        if guard is not None:
            return guard
        linked = await self._link_and_sync(force=True)
        self._resync_cart_from_products(linked.products)
        return rx.toast.info("Storefront synced.")

    # ----- storefront filters --------------------------------------------

    @rx.event(debounce=220)
    def set_search_query(self, value: str):
        """Debounced search query for the storefront."""
        self.search_query = value

    @rx.event
    def set_selected_category(self, category: str):
        """Select an active category pill on the storefront."""
        self.selected_category = category

    @rx.event
    def reset_filters(self):
        """Clear storefront search and category filter."""
        self.search_query = ""
        self.search_key += 1
        self.selected_category = "All"

    # ----- cart operations -----------------------------------------------

    @rx.event
    async def add_to_cart(self, product_id: int):
        """Add one unit, refusing to exceed live available stock."""
        guard = await self._require_user()
        if guard is not None:
            return guard

        product = data.get_product(product_id)
        if product is None or product.archived:
            linked = await self._link_and_sync(force=True)
            self._resync_cart_from_products(linked.products)
            return rx.toast.error("That item is no longer available.")

        in_cart = next(
            (i.quantity for i in self.cart if i.product_id == product_id), 0
        )
        if in_cart + 1 > product.stock:
            linked = await self._link_and_sync(force=False)
            self._resync_cart_from_products(linked.products)
            return rx.toast.error(
                f"Only {product.stock} in stock for {product.name}."
            )

        new_qty = in_cart + 1
        updated_item = _make_cart_item(product, new_qty)
        if in_cart == 0:
            self.cart = [*self.cart, updated_item]
        else:
            self.cart = [
                updated_item if i.product_id == product_id else i for i in self.cart
            ]
        return rx.toast.success(f"Added {product.name} to cart ({new_qty}).")

    @rx.event
    async def increment(self, product_id: int):
        """Raise a cart line by one unit, within live available stock."""
        return await self.add_to_cart(product_id)

    @rx.event
    def decrement(self, product_id: int):
        """Lower a cart line by one unit, removing it at zero."""
        target = next((i for i in self.cart if i.product_id == product_id), None)
        if target is None:
            return
        new_qty = target.quantity - 1
        if new_qty <= 0:
            self.cart = [i for i in self.cart if i.product_id != product_id]
            return rx.toast.info(f"Removed {target.name} from cart.")
        new_line_total = round(target.price * new_qty, 2)
        updated = CartItem(
            product_id=target.product_id,
            name=target.name,
            price=target.price,
            price_display=format_currency(target.price),
            quantity=new_qty,
            available=target.available,
            line_total=new_line_total,
            line_total_display=format_currency(new_line_total),
            image_url=target.image_url,
        )
        self.cart = [
            updated if i.product_id == product_id else i for i in self.cart
        ]

    @rx.event
    def remove_from_cart(self, product_id: int):
        """Drop a cart line entirely."""
        target = next((i for i in self.cart if i.product_id == product_id), None)
        self.cart = [i for i in self.cart if i.product_id != product_id]
        if target is not None:
            return rx.toast.info(f"Removed {target.name} from cart.")

    @rx.event
    def clear_cart(self):
        """Empty the cart."""
        self.cart = []
        return rx.toast.info("Cart cleared.")

    @rx.event
    async def checkout(self):
        """Finalise the order, deduct stock, and broadcast real-time sync."""
        guard = await self._require_user()
        if guard is not None:
            return guard

        auth = await self.get_state(AuthState)
        lines = [(item.product_id, item.quantity) for item in self.cart]
        ok, message, order = data.checkout(auth.username, lines)

        if not ok:
            linked = await self._link_and_sync(force=True)
            self._resync_cart_from_products(linked.products)
            return rx.toast.error(message)

        self.cart = []
        await self._link_and_sync(force=True)
        summary = (
            f"{message} {order.item_count} item(s) — total PHP {order.total_display}"
            if order is not None
            else message
        )
        return rx.toast.success(summary, position="top-right", duration=5000)
