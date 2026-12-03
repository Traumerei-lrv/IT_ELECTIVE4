"""Shared header: role-based dropdown menu, session badge and logout."""

from __future__ import annotations

import reflex as rx

from ..state.auth import AuthState
from ..state.cart import CartState
from .logo import ebai_logo


def _nav_menu_item(
    label: str,
    icon: str,
    route: str,
    trailing: rx.Component | None = None,
) -> rx.Component:
    """One navigation entry inside the dropdown menu."""
    is_active = AuthState.current_path == route
    items: list[rx.Component] = [
        rx.icon(
            icon,
            size=16,
            color=rx.cond(is_active, "var(--accent-10)", "var(--gray-10)"),
        ),
        rx.text(
            label,
            size="2",
            weight=rx.cond(is_active, "bold", "medium"),
            color=rx.cond(is_active, "var(--accent-11)", "var(--gray-12)"),
        ),
        rx.spacer(),
    ]
    if trailing is not None:
        items.append(trailing)
    items.append(
        rx.cond(
            is_active,
            rx.box(
                width="6px",
                height="6px",
                border_radius="999px",
                background="var(--accent-9)",
            ),
        )
    )
    return rx.menu.item(
        rx.hstack(*items, width="100%", align="center", spacing="2"),
        on_click=rx.redirect(route),
        cursor="pointer",
    )


def role_menu() -> rx.Component:
    """Dropdown navigation menu switched on the signed-in role."""
    return rx.menu.root(
        rx.menu.trigger(
            rx.button(
                rx.icon("menu", size=16),
                "Menu",
                rx.cond(
                    (~AuthState.is_admin) & (CartState.cart_count > 0),
                    rx.badge(
                        CartState.cart_count,
                        color_scheme="blue",
                        radius="full",
                        size="1",
                    ),
                ),
                variant="soft",
                color_scheme="gray",
                size="2",
                cursor="pointer",
            )
        ),
        rx.menu.content(
            rx.text(
                rx.cond(AuthState.is_admin, "ADMIN MENU", "STORE MENU"),
                size="1",
                weight="bold",
                color="var(--gray-10)",
                letter_spacing="0.06em",
                padding="0.25rem 0.6rem",
            ),
            rx.menu.separator(),
            rx.cond(
                AuthState.is_admin,
                rx.fragment(
                    _nav_menu_item("Inventory", "package", "/admin"),
                    _nav_menu_item("Orders", "receipt-text", "/admin/orders"),
                ),
                rx.fragment(
                    _nav_menu_item("Storefront", "store", "/store"),
                    _nav_menu_item(
                        "Cart",
                        "shopping-cart",
                        "/cart",
                        trailing=rx.cond(
                            CartState.cart_count > 0,
                            rx.badge(
                                CartState.cart_count,
                                color_scheme="blue",
                                radius="full",
                                size="1",
                            ),
                        ),
                    ),
                ),
            ),
            min_width="210px",
        ),
    )


def navbar() -> rx.Component:
    """The app header shown on every protected page."""
    return rx.hstack(
        rx.hstack(
            role_menu(),
            rx.link(
                ebai_logo(height="30px"),
                href=AuthState.home_route,
                underline="none",
            ),
            align="center",
            spacing="3",
        ),
        rx.spacer(),
        rx.badge(
            AuthState.role.upper(),
            color_scheme="blue",
            variant="soft",
            size="2",
        ),
        rx.color_mode.button(),
        rx.button(
            rx.icon("log-out", size=16),
            "Logout",
            on_click=AuthState.logout,
            color_scheme="red",
            variant="soft",
            cursor="pointer",
        ),
        width="100%",
        padding="0.75rem 1.5rem",
        align="center",
        spacing="3",
        border_bottom="1px solid var(--gray-5)",
        wrap="wrap",
    )


def page_shell(
    *children: rx.Component,
    max_width: str = "1150px",
    padding: str = "1.5rem",
    spacing: str = "4",
) -> rx.Component:
    """Standard layout: navbar above a padded content column."""
    return rx.vstack(
        navbar(),
        rx.vstack(
            *children,
            width="100%",
            max_width=max_width,
            padding=padding,
            spacing=spacing,
        ),
        width="100%",
        align="center",
        spacing="0",
        min_height="100vh",
    )
