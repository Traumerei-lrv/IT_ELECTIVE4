"""Admin -> Analytics: real-time inventory & sales data visualizations."""

from __future__ import annotations

import reflex as rx

from ..components.charts import (
    category_inventory_chart,
    revenue_trend_chart,
    stock_health_chart,
    stock_levels_chart,
    top_products_chart,
)
from ..components.common import stat_card
from ..components.navbar import page_shell
from ..state.inventory import InventoryState
from ..state.store_sync import StoreSyncState


def admin_analytics_page() -> rx.Component:
    """Dedicated Admin analytics screen synced in real time via StoreSyncState."""
    return page_shell(
        rx.flex(
            rx.vstack(
                rx.heading("Analytics", size=rx.breakpoints(initial="6", sm="7")),
                rx.text(
                    "Live inventory valuation, stock health, and storefront sales metrics.",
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
                    "Sync Now",
                    on_click=InventoryState.refresh,
                    variant="soft",
                    size="2",
                    cursor="pointer",
                ),
                rx.link(
                    rx.button(
                        rx.icon("package", size=15),
                        "Manage Inventory",
                        size="2",
                        cursor="pointer",
                    ),
                    href="/admin",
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
            stat_card(
                "Inventory Value",
                rx.text("PHP ", StoreSyncState.total_inventory_value_display, as_="span"),
                "wallet",
                "blue",
            ),
            stat_card(
                "Total Revenue",
                rx.text("PHP ", StoreSyncState.total_revenue_display, as_="span"),
                "circle-dollar-sign",
                "green",
            ),
            stat_card(
                "Units in Stock",
                StoreSyncState.total_units_in_stock,
                "boxes",
                "purple",
            ),
            stat_card(
                "Units Sold",
                StoreSyncState.total_units_sold,
                "shopping-bag",
                "orange",
            ),
            columns=rx.breakpoints(initial="1", sm="2", lg="4"),
            spacing="3",
            width="100%",
        ),
        rx.grid(
            stock_health_chart(height=230),
            stock_levels_chart(height=260),
            category_inventory_chart(height=260),
            top_products_chart(height=260),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        revenue_trend_chart(height=270),
    )
