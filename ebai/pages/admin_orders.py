"""Admin -> Orders: the incoming checkout log."""

from __future__ import annotations

import reflex as rx

from ..components.navbar import page_shell
from ..models import Order
from ..state.inventory import InventoryState


def order_row(order: Order) -> rx.Component:
    """One row of the checkout log."""
    return rx.table.row(
        rx.table.cell(rx.text("#", order.id.to_string(), weight="medium")),
        rx.table.cell(
            rx.badge(order.username, color_scheme="blue", variant="soft")
        ),
        rx.table.cell(rx.text(order.placed_at, size="2", color_scheme="gray")),
        rx.table.cell(rx.text(order.summary, size="2")),
        rx.table.cell(rx.text(order.item_count.to_string())),
        rx.table.cell(
            rx.text("PHP ", order.total.to_string(), weight="medium")
        ),
    )


def admin_orders_page() -> rx.Component:
    """Admin order / checkout log screen."""
    return page_shell(
        rx.hstack(
            rx.vstack(
                rx.heading("Orders", size="7"),
                rx.text(
                    "Checkouts recorded from the storefront, newest first.",
                    color_scheme="gray",
                    size="2",
                ),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.button(
                rx.icon("refresh-cw", size=16),
                "Refresh",
                on_click=InventoryState.refresh,
                variant="soft",
            ),
            width="100%",
            align="center",
            spacing="3",
            wrap="wrap",
        ),
        rx.card(
            rx.cond(
                InventoryState.orders.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Order"),
                            rx.table.column_header_cell("User"),
                            rx.table.column_header_cell("Placed At"),
                            rx.table.column_header_cell("Items"),
                            rx.table.column_header_cell("Qty"),
                            rx.table.column_header_cell("Total"),
                        )
                    ),
                    rx.table.body(rx.foreach(InventoryState.orders, order_row)),
                    variant="surface",
                    width="100%",
                ),
                rx.center(
                    rx.vstack(
                        rx.icon("receipt-text", size=32, color="var(--gray-8)"),
                        rx.text(
                            "No orders yet. Checkouts will appear here.",
                            color_scheme="gray",
                        ),
                        align="center",
                        spacing="2",
                    ),
                    padding="2rem",
                    width="100%",
                ),
            ),
            width="100%",
        ),
    )
