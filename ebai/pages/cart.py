"""User -> Cart: responsive quantity controls, live stock checks, and checkout."""

from __future__ import annotations

import reflex as rx

from ..components.common import product_image
from ..components.navbar import page_shell
from ..models import CartItem
from ..state.cart import CartState
from ..state.store_sync import StoreSyncState


def _live_available(item: CartItem) -> rx.Var[int]:
    """Read real-time stock from StoreSyncState, falling back to cart snapshot."""
    key = item.product_id.to_string()
    return rx.cond(
        StoreSyncState.product_stock_map.contains(key),
        StoreSyncState.product_stock_map[key],
        item.available,
    )


def cart_row(item: CartItem) -> rx.Component:
    """One desktop table row of the shopping cart."""
    live_stock = _live_available(item)
    return rx.table.row(
        rx.table.cell(
            rx.hstack(
                product_image(
                    item.image_url,
                    item.name,
                    width="44px",
                    height="44px",
                    radius="8px",
                    icon_size=18,
                ),
                rx.vstack(
                    rx.text(item.name, weight="medium"),
                    rx.text(
                        live_stock.to_string(),
                        " available",
                        size="1",
                        color_scheme=rx.cond(item.quantity > live_stock, "red", "gray"),
                    ),
                    spacing="0",
                    align="start",
                ),
                align="center",
                spacing="3",
            )
        ),
        rx.table.cell(
            rx.text("PHP ", item.price_display, size="2", white_space="nowrap")
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("minus", size=14),
                    on_click=CartState.decrement(item.product_id),
                    size="1",
                    variant="soft",
                    cursor="pointer",
                    aria_label="Decrease quantity",
                ),
                rx.text(
                    item.quantity.to_string(),
                    weight="medium",
                    width="2rem",
                    text_align="center",
                ),
                rx.button(
                    rx.icon("plus", size=14),
                    on_click=CartState.increment(item.product_id),
                    size="1",
                    variant="soft",
                    disabled=item.quantity >= live_stock,
                    cursor="pointer",
                    aria_label="Increase quantity",
                ),
                align="center",
                spacing="2",
            )
        ),
        rx.table.cell(
            rx.text(
                "PHP ",
                item.line_total_display,
                weight="medium",
                white_space="nowrap",
            )
        ),
        rx.table.cell(
            rx.button(
                rx.icon("trash-2", size=14),
                on_click=CartState.remove_from_cart(item.product_id),
                size="1",
                variant="soft",
                color_scheme="red",
                cursor="pointer",
                aria_label="Remove from cart",
            )
        ),
    )


def cart_mobile_card(item: CartItem) -> rx.Component:
    """Touch-friendly mobile cart card."""
    live_stock = _live_available(item)
    return rx.card(
        rx.vstack(
            rx.hstack(
                product_image(
                    item.image_url,
                    item.name,
                    width="56px",
                    height="56px",
                    radius="10px",
                    icon_size=20,
                ),
                rx.vstack(
                    rx.text(item.name, weight="bold", size="3"),
                    rx.text("PHP ", item.price_display, " each", size="2", color_scheme="gray"),
                    rx.text(
                        live_stock.to_string(),
                        " available",
                        size="1",
                        color_scheme=rx.cond(item.quantity > live_stock, "red", "gray"),
                    ),
                    spacing="0",
                    align="start",
                    flex="1",
                ),
                rx.button(
                    rx.icon("trash-2", size=15),
                    on_click=CartState.remove_from_cart(item.product_id),
                    size="2",
                    variant="soft",
                    color_scheme="red",
                    cursor="pointer",
                    aria_label="Remove from cart",
                ),
                width="100%",
                align="start",
                spacing="3",
            ),
            rx.divider(),
            rx.hstack(
                rx.hstack(
                    rx.button(
                        rx.icon("minus", size=15),
                        on_click=CartState.decrement(item.product_id),
                        size="2",
                        variant="soft",
                        cursor="pointer",
                        aria_label="Decrease quantity",
                    ),
                    rx.text(
                        item.quantity.to_string(),
                        weight="bold",
                        width="2rem",
                        text_align="center",
                    ),
                    rx.button(
                        rx.icon("plus", size=15),
                        on_click=CartState.increment(item.product_id),
                        size="2",
                        variant="soft",
                        disabled=item.quantity >= live_stock,
                        cursor="pointer",
                        aria_label="Increase quantity",
                    ),
                    align="center",
                    spacing="2",
                ),
                rx.spacer(),
                rx.text("PHP ", item.line_total_display, weight="bold", size="3"),
                width="100%",
                align="center",
            ),
            spacing="3",
            width="100%",
        ),
        width="100%",
        padding="0.9rem",
    )


def cart_page() -> rx.Component:
    """Responsive shopping cart and checkout screen."""
    return page_shell(
        rx.flex(
            rx.vstack(
                rx.heading("Your Cart", size=rx.breakpoints(initial="6", sm="7")),
                rx.text(
                    "Adjust quantities, then check out.",
                    color_scheme="gray",
                    size="2",
                ),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.link(
                rx.button(
                    rx.icon("arrow-left", size=15),
                    "Back to Storefront",
                    variant="soft",
                    size="2",
                    cursor="pointer",
                ),
                href="/store",
                underline="none",
            ),
            width="100%",
            direction=rx.breakpoints(initial="column", sm="row"),
            align=rx.breakpoints(initial="start", sm="center"),
            gap="0.75rem",
        ),
        rx.cond(
            CartState.cart_is_empty,
            rx.card(
                rx.center(
                    rx.vstack(
                        rx.icon("shopping-cart", size=32, color="var(--gray-8)"),
                        rx.text("Your cart is empty.", color_scheme="gray"),
                        rx.link(
                            rx.button("Browse the storefront", cursor="pointer"),
                            href="/store",
                            underline="none",
                        ),
                        align="center",
                        spacing="3",
                    ),
                    padding="2.5rem",
                    width="100%",
                ),
                width="100%",
            ),
            rx.vstack(
                # Desktop table view.
                rx.card(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    rx.table.column_header_cell("Item"),
                                    rx.table.column_header_cell("Price"),
                                    rx.table.column_header_cell("Quantity"),
                                    rx.table.column_header_cell("Line Total"),
                                    rx.table.column_header_cell(""),
                                )
                            ),
                            rx.table.body(rx.foreach(CartState.cart, cart_row)),
                            variant="surface",
                            width="100%",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    width="100%",
                    display=["none", "none", "block"],
                ),
                # Mobile card view.
                rx.vstack(
                    rx.foreach(CartState.cart, cart_mobile_card),
                    width="100%",
                    spacing="3",
                    display=["flex", "flex", "none"],
                ),
                rx.card(
                    rx.hstack(
                        rx.vstack(
                            rx.text("Items", size="1", color_scheme="gray"),
                            rx.heading(CartState.cart_count, size="5"),
                            spacing="0",
                            align="start",
                        ),
                        rx.spacer(),
                        rx.vstack(
                            rx.text("Total", size="1", color_scheme="gray"),
                            rx.heading(
                                "PHP ",
                                CartState.cart_total_display,
                                size=rx.breakpoints(initial="5", sm="7"),
                            ),
                            spacing="0",
                            align="end",
                        ),
                        width="100%",
                        align="center",
                    ),
                    rx.divider(margin_y="1rem"),
                    rx.flex(
                        rx.button(
                            "Clear Cart",
                            on_click=CartState.clear_cart,
                            variant="soft",
                            color_scheme="gray",
                            width=rx.breakpoints(initial="100%", sm="auto"),
                            cursor="pointer",
                        ),
                        rx.spacer(),
                        rx.button(
                            rx.icon("credit-card", size=16),
                            "Checkout",
                            on_click=CartState.checkout,
                            size="3",
                            width=rx.breakpoints(initial="100%", sm="auto"),
                            cursor="pointer",
                        ),
                        direction=rx.breakpoints(initial="column-reverse", sm="row"),
                        align="center",
                        gap="0.75rem",
                        width="100%",
                    ),
                    width="100%",
                ),
                width="100%",
                spacing="3",
            ),
        ),
    )
