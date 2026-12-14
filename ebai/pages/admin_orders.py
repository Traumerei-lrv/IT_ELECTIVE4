"""Admin -> Orders: live incoming checkout log, sales KPIs, and revenue trend."""

from __future__ import annotations

import reflex as rx

from ..components.charts import revenue_trend_chart
from ..components.common import stat_card
from ..components.navbar import page_shell
from ..models import Order
from ..state.inventory import InventoryState
from ..state.store_sync import StoreSyncState


def order_row(order: Order) -> rx.Component:
    """One desktop table row of the checkout log."""
    return rx.table.row(
        rx.table.cell(rx.text("#", order.id.to_string(), weight="medium")),
        rx.table.cell(
            rx.badge(order.username, color_scheme="blue", variant="soft")
        ),
        rx.table.cell(
            rx.text(
                order.placed_at,
                size="2",
                color_scheme="gray",
                white_space="nowrap",
            )
        ),
        rx.table.cell(rx.text(order.summary, size="2")),
        rx.table.cell(rx.text(order.item_count.to_string())),
        rx.table.cell(
            rx.text(
                "PHP ",
                order.total_display,
                weight="medium",
                white_space="nowrap",
            )
        ),
    )


def order_mobile_card(order: Order) -> rx.Component:
    """Touch-friendly mobile order receipt card."""
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.text("#", order.id.to_string(), weight="bold", size="3"),
                rx.badge(order.username, color_scheme="blue", variant="soft"),
                rx.spacer(),
                rx.text("PHP ", order.total_display, weight="bold", size="3"),
                width="100%",
                align="center",
                spacing="2",
            ),
            rx.text(order.summary, size="2"),
            rx.hstack(
                rx.text(order.placed_at, size="1", color_scheme="gray"),
                rx.spacer(),
                rx.badge(
                    order.item_count.to_string(),
                    " item(s)",
                    color_scheme="gray",
                    variant="soft",
                    size="1",
                ),
                width="100%",
                align="center",
            ),
            spacing="2",
            width="100%",
            align="start",
        ),
        width="100%",
        padding="0.9rem",
    )


def admin_orders_page() -> rx.Component:
    """Admin order / checkout log screen synced in real time."""
    return page_shell(
        rx.flex(
            rx.vstack(
                rx.heading("Orders", size=rx.breakpoints(initial="6", sm="7")),
                rx.text(
                    "Live checkouts recorded from the storefront, newest first.",
                    color_scheme="gray",
                    size="2",
                ),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.hstack(
                rx.button(
                    rx.icon("refresh-cw", size=15),
                    "Sync",
                    on_click=InventoryState.refresh,
                    variant="soft",
                    size="2",
                    cursor="pointer",
                ),
                rx.link(
                    rx.button(
                        rx.icon("bar-chart-3", size=15),
                        "Full Analytics",
                        variant="outline",
                        size="2",
                        cursor="pointer",
                    ),
                    href="/admin/analytics",
                    underline="none",
                ),
                spacing="2",
                wrap="wrap",
            ),
            width="100%",
            direction=rx.breakpoints(initial="column", sm="row"),
            align=rx.breakpoints(initial="start", sm="center"),
            gap="0.75rem",
        ),
        rx.grid(
            stat_card("Total Orders", StoreSyncState.order_count, "receipt-text", "blue"),
            stat_card(
                "Total Revenue",
                rx.text("PHP ", StoreSyncState.total_revenue_display, as_="span"),
                "circle-dollar-sign",
                "green",
            ),
            stat_card(
                "Units Sold", StoreSyncState.total_units_sold, "shopping-bag", "purple"
            ),
            stat_card(
                "Avg Order",
                rx.text("PHP ", StoreSyncState.avg_order_value_display, as_="span"),
                "trending-up",
                "orange",
            ),
            columns=rx.breakpoints(initial="1", sm="2", lg="4"),
            spacing="3",
            width="100%",
        ),
        revenue_trend_chart(height=230),
        rx.cond(
            StoreSyncState.orders.length() > 0,
            rx.fragment(
                rx.card(
                    rx.box(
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
                            rx.table.body(
                                rx.foreach(StoreSyncState.orders, order_row)
                            ),
                            variant="surface",
                            width="100%",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    width="100%",
                    display=["none", "none", "block"],
                ),
                rx.vstack(
                    rx.foreach(StoreSyncState.orders, order_mobile_card),
                    width="100%",
                    spacing="3",
                    display=["flex", "flex", "none"],
                ),
            ),
            rx.card(
                rx.center(
                    rx.vstack(
                        rx.icon("receipt-text", size=32, color="var(--gray-8)"),
                        rx.text(
                            "No orders yet. Checkouts will appear here in real time.",
                            color_scheme="gray",
                            text_align="center",
                        ),
                        align="center",
                        spacing="2",
                    ),
                    padding="2rem",
                    width="100%",
                ),
                width="100%",
            ),
        ),
    )
