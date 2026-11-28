"""Shared header: role-based menu, session badge and logout."""

from __future__ import annotations

import reflex as rx

from ..state.auth import AuthState
from ..state.cart import CartState
from .logo import ebai_logo


def menu_link(label: str, icon: str, route: str) -> rx.Component:
    """One menu entry, highlighted when it is the current route."""
    is_active = AuthState.current_path == route
    return rx.link(
        rx.hstack(
            rx.icon(icon, size=16),
            rx.text(label, size="2", weight="medium"),
            align="center",
            spacing="2",
        ),
        href=route,
        padding="0.4rem 0.75rem",
        border_radius="var(--radius-3)",
        background=rx.cond(is_active, "var(--accent-4)", "transparent"),
        color=rx.cond(is_active, "var(--accent-11)", "var(--gray-11)"),
        text_decoration="none",
        _hover={"background": "var(--gray-3)"},
    )


def cart_menu_link() -> rx.Component:
    """Cart entry, carrying a live count badge."""
    is_active = AuthState.current_path == "/cart"
    return rx.link(
        rx.hstack(
            rx.icon("shopping-cart", size=16),
            rx.text("Cart", size="2", weight="medium"),
            rx.cond(
                CartState.cart_count > 0,
                rx.badge(CartState.cart_count, color_scheme="blue", radius="full"),
            ),
            align="center",
            spacing="2",
        ),
        href="/cart",
        padding="0.4rem 0.75rem",
        border_radius="var(--radius-3)",
        background=rx.cond(is_active, "var(--accent-4)", "transparent"),
        color=rx.cond(is_active, "var(--accent-11)", "var(--gray-11)"),
        text_decoration="none",
        _hover={"background": "var(--gray-3)"},
    )


def role_menu() -> rx.Component:
    """The menu, switched on the signed-in role."""
    return rx.cond(
        AuthState.is_admin,
        rx.hstack(
            menu_link("Inventory", "package", "/admin"),
            menu_link("Orders", "receipt-text", "/admin/orders"),
            spacing="1",
            align="center",
        ),
        rx.hstack(
            menu_link("Storefront", "store", "/store"),
            cart_menu_link(),
            spacing="1",
            align="center",
        ),
    )


def navbar() -> rx.Component:
    """The app header shown on every protected page."""
    return rx.hstack(
        ebai_logo(height="30px"),
        rx.divider(orientation="vertical", size="2"),
        role_menu(),
        rx.spacer(),
        rx.badge(AuthState.role.upper(), color_scheme="blue", variant="soft"),
        rx.text(AuthState.username, weight="medium", size="2"),
        rx.color_mode.button(),
        rx.button(
            rx.icon("log-out", size=16),
            "Logout",
            on_click=AuthState.logout,
            color_scheme="red",
            variant="soft",
        ),
        width="100%",
        padding="0.75rem 1.5rem",
        align="center",
        spacing="3",
        border_bottom="1px solid var(--gray-5)",
        wrap="wrap",
    )


def page_shell(*children: rx.Component) -> rx.Component:
    """Standard layout: navbar above a padded content column."""
    return rx.vstack(
        navbar(),
        rx.vstack(
            *children,
            width="100%",
            max_width="1150px",
            padding="1.5rem",
            spacing="4",
        ),
        width="100%",
        align="center",
        spacing="0",
        min_height="100vh",
    )
