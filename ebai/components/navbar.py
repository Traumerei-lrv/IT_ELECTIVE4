"""Shared responsive header: desktop nav pills, mobile menu, role badge, and logout."""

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
    """One navigation entry inside the mobile/tablet dropdown menu."""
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


def _desktop_nav_pill(
    label: str,
    icon: str,
    route: str,
    trailing: rx.Component | None = None,
) -> rx.Component:
    """Direct one-click navigation tab shown on tablet/desktop viewports."""
    is_active = AuthState.current_path == route
    children: list[rx.Component] = [
        rx.icon(icon, size=15),
        rx.text(label, size="2", weight="medium"),
    ]
    if trailing is not None:
        children.append(trailing)
    return rx.link(
        rx.button(
            *children,
            variant=rx.cond(is_active, "soft", "ghost"),
            color_scheme=rx.cond(is_active, "blue", "gray"),
            size="2",
            cursor="pointer",
        ),
        href=route,
        underline="none",
    )


def _desktop_nav() -> rx.Component:
    """Inline desktop navigation pills switched on the signed-in role."""
    return rx.hstack(
        rx.cond(
            AuthState.is_admin,
            rx.fragment(
                _desktop_nav_pill("Inventory", "package", "/admin"),
                _desktop_nav_pill("Analytics", "bar-chart-3", "/admin/analytics"),
                _desktop_nav_pill("Orders", "receipt-text", "/admin/orders"),
            ),
            rx.fragment(
                _desktop_nav_pill("Storefront", "store", "/store"),
                _desktop_nav_pill(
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
        spacing="1",
        align="center",
        display=["none", "none", "flex"],
    )


def role_menu() -> rx.Component:
    """Compact dropdown navigation menu for mobile and small tablet screens."""
    return rx.box(
        rx.menu.root(
            rx.menu.trigger(
                rx.button(
                    rx.icon("menu", size=16),
                    rx.text("Menu", display=["none", "inline"], size="2"),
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
                    aria_label="Open navigation menu",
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
                        _nav_menu_item("Analytics", "bar-chart-3", "/admin/analytics"),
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
        ),
        display=["block", "block", "none"],
    )


def navbar() -> rx.Component:
    """Responsive app header shown on every protected page."""
    return rx.box(
        rx.hstack(
            rx.hstack(
                role_menu(),
                rx.link(
                    ebai_logo(height="28px"),
                    href=AuthState.home_route,
                    underline="none",
                ),
                rx.box(
                    width="1px",
                    height="20px",
                    background="var(--gray-5)",
                    display=["none", "none", "block"],
                ),
                _desktop_nav(),
                align="center",
                spacing="3",
            ),
            rx.spacer(),
            rx.hstack(
                rx.badge(
                    AuthState.role.upper(),
                    color_scheme="blue",
                    variant="soft",
                    size="2",
                    display=["none", "inline-flex"],
                ),
                rx.color_mode.button(size="2", variant="ghost"),
                rx.button(
                    rx.icon("log-out", size=15),
                    rx.text("Logout", display=["none", "inline"], size="2"),
                    on_click=AuthState.logout,
                    color_scheme="red",
                    variant="soft",
                    size="2",
                    cursor="pointer",
                    aria_label="Logout",
                ),
                align="center",
                spacing="2",
            ),
            width="100%",
            max_width="1360px",
            margin="0 auto",
            padding_x=["0.75rem", "1.25rem", "1.5rem"],
            padding_y="0.65rem",
            align="center",
            spacing="2",
        ),
        width="100%",
        position="sticky",
        top="0",
        z_index="40",
        background="var(--color-background)",
        border_bottom="1px solid var(--gray-5)",
        backdrop_filter="blur(8px)",
    )


def page_shell(
    *children: rx.Component,
    max_width: str = "1200px",
    padding: str | list[str] | rx.breakpoints = None,
    spacing: str = "4",
) -> rx.Component:
    """Standard layout: sticky responsive navbar above a padded content column."""
    effective_padding = (
        padding
        if padding is not None
        else rx.breakpoints(initial="0.9rem", sm="1.25rem", md="1.5rem")
    )
    return rx.vstack(
        navbar(),
        rx.vstack(
            *children,
            width="100%",
            max_width=max_width,
            padding=effective_padding,
            spacing=spacing,
        ),
        width="100%",
        align="center",
        spacing="0",
        min_height="100vh",
    )
