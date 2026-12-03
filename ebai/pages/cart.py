"""User -> Cart: quantity controls, totals and checkout."""

from __future__ import annotations

import reflex as rx

from ..components.common import product_image
from ..components.navbar import page_shell
from ..models import CartItem
from ..state.cart import CartState


def cart_row(item: CartItem) -> rx.Component:
    """One line of the cart table."""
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
                        item.available.to_string(),
                        " available",
                        size="1",
                        color_scheme="gray",
                    ),
                    spacing="0",
                    align="start",
                ),
                align="center",
                spacing="3",
            )
        ),
        rx.table.cell(rx.text("PHP ", item.price.to_string(), size="2")),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("minus", size=14),
                    on_click=CartState.decrement(item.product_id),
                    size="1",
                    variant="soft",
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
                    disabled=item.quantity >= item.available,
                ),
                align="center",
                spacing="2",
            )
        ),
        rx.table.cell(
            rx.text("PHP ", item.line_total.to_string(), weight="medium")
        ),
        rx.table.cell(
            rx.button(
                rx.icon("trash-2", size=14),
                on_click=CartState.remove_from_cart(item.product_id),
                size="1",
                variant="soft",
                color_scheme="red",
            )
        ),
    )


def cart_page() -> rx.Component:
    """Shopping cart and checkout screen."""
    return page_shell(
        rx.hstack(
            rx.vstack(
                rx.heading("Your Cart", size="7"),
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
                    rx.icon("arrow-left", size=16),
                    "Back to Storefront",
                    variant="soft",
                ),
                href="/store",
            ),
            width="100%",
            align="center",
            spacing="3",
            wrap="wrap",
        ),
        rx.cond(
            CartState.cart_is_empty,
            rx.card(
                rx.center(
                    rx.vstack(
                        rx.icon("shopping-cart", size=32, color="var(--gray-8)"),
                        rx.text("Your cart is empty.", color_scheme="gray"),
                        rx.link(
                            rx.button("Browse the storefront"),
                            href="/store",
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
                rx.card(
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
                                CartState.cart_total.to_string(),
                                size="7",
                            ),
                            spacing="0",
                            align="end",
                        ),
                        width="100%",
                        align="center",
                    ),
                    rx.divider(margin_y="1rem"),
                    rx.hstack(
                        rx.button(
                            "Clear Cart",
                            on_click=CartState.clear_cart,
                            variant="soft",
                            color_scheme="gray",
                        ),
                        rx.spacer(),
                        rx.button(
                            rx.icon("credit-card", size=16),
                            "Checkout",
                            on_click=CartState.checkout,
                            size="3",
                        ),
                        width="100%",
                        align="center",
                    ),
                    width="100%",
                ),
                width="100%",
                spacing="3",
            ),
        ),
    )
