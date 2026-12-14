"""Ebai - inventory management and storefront checkout, built with Reflex."""

from __future__ import annotations

import reflex as rx

from .pages.admin_analytics import admin_analytics_page
from .pages.admin_inventory import admin_inventory_page
from .pages.admin_orders import admin_orders_page
from .pages.cart import cart_page
from .pages.landing import landing_page
from .pages.login import login_page
from .pages.store import store_page
from .state.auth import AuthState
from .state.cart import CartState
from .state.inventory import InventoryState

# Theme is configured via RadixThemesPlugin in rxconfig.py.
app = rx.App()

# Public routes.
app.add_page(
    landing_page,
    route="/",
    title="Ebai - Inventory Management",
)
app.add_page(
    login_page,
    route="/login",
    title="Ebai - Sign in",
    on_load=AuthState.redirect_if_logged_in,
)

# Admin routes.
app.add_page(
    admin_inventory_page,
    route="/admin",
    title="Ebai - Inventory",
    on_load=InventoryState.load_admin,
)
app.add_page(
    admin_analytics_page,
    route="/admin/analytics",
    title="Ebai - Analytics",
    on_load=InventoryState.load_admin,
)
app.add_page(
    admin_orders_page,
    route="/admin/orders",
    title="Ebai - Orders",
    on_load=InventoryState.load_admin,
)

# User routes.
app.add_page(
    store_page,
    route="/store",
    title="Ebai - Storefront",
    on_load=CartState.load_store,
)
app.add_page(
    cart_page,
    route="/cart",
    title="Ebai - Cart",
    on_load=CartState.load_store,
)
