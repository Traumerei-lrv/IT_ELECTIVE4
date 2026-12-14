"""Responsive Recharts data visualizations backed by real-time StoreSyncState."""

from __future__ import annotations

import reflex as rx

from ..models import LOW_STOCK_THRESHOLD, STATUS_CHART_COLORS, STATUS_LOW, STATUS_NORMAL, STATUS_OUT, STATUS_OVER
from ..state.store_sync import StoreSyncState


def _chart_card(
    title: str,
    subtitle: str,
    body: rx.Component,
    *,
    trailing: rx.Component | None = None,
) -> rx.Component:
    """Consistent, responsive card shell for every analytics chart."""
    header_items: list[rx.Component] = [
        rx.vstack(
            rx.heading(title, size="4", weight="bold"),
            rx.text(subtitle, size="1", color_scheme="gray"),
            spacing="0",
            align="start",
        ),
        rx.spacer(),
    ]
    if trailing is not None:
        header_items.append(trailing)

    return rx.card(
        rx.vstack(
            rx.hstack(*header_items, width="100%", align="center", wrap="wrap", spacing="2"),
            body,
            spacing="3",
            width="100%",
        ),
        width="100%",
        padding=["1rem", "1.25rem"],
    )


def _empty_chart(icon: str, message: str, height: str = "240px") -> rx.Component:
    """Centered empty-state placeholder inside a chart card."""
    return rx.center(
        rx.vstack(
            rx.icon(icon, size=28, color="var(--gray-8)"),
            rx.text(message, size="2", color_scheme="gray", text_align="center"),
            align="center",
            spacing="2",
            max_width="280px",
        ),
        width="100%",
        height=height,
        border="1px dashed var(--gray-6)",
        border_radius="10px",
        background="var(--gray-2)",
        padding="1rem",
    )


def _legend_pill(label: str, count, hex_color: str) -> rx.Component:
    """Compact colored legend chip showing a live count."""
    return rx.hstack(
        rx.box(
            width="9px",
            height="9px",
            border_radius="999px",
            background=hex_color,
            flex_shrink="0",
        ),
        rx.text(label, size="1", color_scheme="gray"),
        rx.text(count, size="1", weight="bold"),
        align="center",
        spacing="1",
        padding="0.2rem 0.5rem",
        border_radius="999px",
        background="var(--gray-3)",
    )


def stock_health_chart(height: int = 220) -> rx.Component:
    """Donut chart showing live stock status distribution across active items."""
    chart = rx.cond(
        StoreSyncState.stock_status_chart.length() > 0,
        rx.vstack(
            rx.recharts.responsive_container(
                rx.recharts.pie_chart(
                    rx.recharts.pie(
                        data=StoreSyncState.stock_status_chart,
                        data_key="value",
                        name_key="name",
                        cx="50%",
                        cy="50%",
                        inner_radius="54%",
                        outer_radius="82%",
                        padding_angle=3,
                        stroke="var(--color-panel-solid)",
                        stroke_width=2,
                    ),
                    rx.recharts.graphing_tooltip(),
                ),
                width="100%",
                height=height,
            ),
            rx.flex(
                _legend_pill(
                    STATUS_NORMAL,
                    StoreSyncState.in_stock_count,
                    STATUS_CHART_COLORS[STATUS_NORMAL],
                ),
                _legend_pill(
                    STATUS_LOW,
                    StoreSyncState.low_stock_count,
                    STATUS_CHART_COLORS[STATUS_LOW],
                ),
                _legend_pill(
                    STATUS_OVER,
                    StoreSyncState.overstock_count,
                    STATUS_CHART_COLORS[STATUS_OVER],
                ),
                _legend_pill(
                    STATUS_OUT,
                    StoreSyncState.out_of_stock_count,
                    STATUS_CHART_COLORS[STATUS_OUT],
                ),
                wrap="wrap",
                justify="center",
                gap="0.45rem",
                width="100%",
            ),
            spacing="2",
            width="100%",
        ),
        _empty_chart("pie-chart", "Add active inventory items to see stock health."),
    )
    return _chart_card(
        "Stock Health Breakdown",
        "Active items grouped by live status tag",
        chart,
        trailing=rx.badge(
            StoreSyncState.total_items,
            " active",
            color_scheme="blue",
            variant="soft",
            radius="full",
        ),
    )


def stock_levels_chart(height: int = 250) -> rx.Component:
    """Bar chart showing live stock count per product with Low Stock threshold."""
    chart = rx.cond(
        StoreSyncState.stock_levels_chart.length() > 0,
        rx.recharts.responsive_container(
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(
                    stroke_dasharray="3 3",
                    vertical=False,
                    stroke="var(--gray-5)",
                ),
                rx.recharts.x_axis(
                    data_key="name",
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                ),
                rx.recharts.y_axis(
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                    axis_line=False,
                    allow_decimals=False,
                ),
                rx.recharts.graphing_tooltip(),
                rx.recharts.reference_line(
                    y=LOW_STOCK_THRESHOLD,
                    stroke="#f59e0b",
                    stroke_dasharray="4 4",
                ),
                rx.recharts.bar(
                    data_key="stock",
                    name="Units in Stock",
                    fill="#3b82f6",
                    radius=[6, 6, 0, 0],
                    max_bar_size=44,
                ),
                data=StoreSyncState.stock_levels_chart,
                margin={"top": 12, "right": 12, "left": -14, "bottom": 4},
            ),
            width="100%",
            height=height,
        ),
        _empty_chart("bar-chart-3", "No active products to plot yet."),
    )
    return _chart_card(
        "Live Stock Levels",
        f"Current units per item (dashed line = Low Stock threshold of {LOW_STOCK_THRESHOLD})",
        chart,
        trailing=rx.badge(
            StoreSyncState.total_units_in_stock,
            " units",
            color_scheme="gray",
            variant="soft",
            radius="full",
        ),
    )


def category_inventory_chart(height: int = 260) -> rx.Component:
    """Bar chart comparing active inventory value (PHP) across categories."""
    chart = rx.cond(
        StoreSyncState.category_inventory_chart.length() > 0,
        rx.recharts.responsive_container(
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(
                    stroke_dasharray="3 3",
                    vertical=False,
                    stroke="var(--gray-5)",
                ),
                rx.recharts.x_axis(
                    data_key="category",
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                ),
                rx.recharts.y_axis(
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                    axis_line=False,
                ),
                rx.recharts.graphing_tooltip(),
                rx.recharts.bar(
                    data_key="value",
                    name="Inventory Value (PHP)",
                    fill="#2563eb",
                    radius=[6, 6, 0, 0],
                    max_bar_size=48,
                ),
                data=StoreSyncState.category_inventory_chart,
                margin={"top": 12, "right": 12, "left": 4, "bottom": 4},
            ),
            width="100%",
            height=height,
        ),
        _empty_chart("layers", "Category valuation appears once active items exist."),
    )
    return _chart_card(
        "Inventory Value by Category",
        "Total retail stock valuation (PHP) per category",
        chart,
        trailing=rx.badge(
            "PHP ",
            StoreSyncState.total_inventory_value_display,
            color_scheme="green",
            variant="soft",
            radius="full",
        ),
    )


def revenue_trend_chart(height: int = 250) -> rx.Component:
    """Area chart showing per-order revenue and cumulative sales over recent orders."""
    chart = rx.cond(
        StoreSyncState.revenue_trend_chart.length() > 0,
        rx.recharts.responsive_container(
            rx.recharts.area_chart(
                rx.recharts.cartesian_grid(
                    stroke_dasharray="3 3",
                    vertical=False,
                    stroke="var(--gray-5)",
                ),
                rx.recharts.x_axis(
                    data_key="order",
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                ),
                rx.recharts.y_axis(
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                    axis_line=False,
                ),
                rx.recharts.graphing_tooltip(),
                rx.recharts.legend(),
                rx.recharts.area(
                    type_="monotone",
                    data_key="cumulative",
                    name="Cumulative (PHP)",
                    stroke="#10b981",
                    fill="#10b981",
                    fill_opacity=0.14,
                    stroke_width=2,
                ),
                rx.recharts.area(
                    type_="monotone",
                    data_key="revenue",
                    name="Order Total (PHP)",
                    stroke="#2563eb",
                    fill="#3b82f6",
                    fill_opacity=0.22,
                    stroke_width=2,
                ),
                data=StoreSyncState.revenue_trend_chart,
                margin={"top": 12, "right": 12, "left": 4, "bottom": 4},
            ),
            width="100%",
            height=height,
        ),
        _empty_chart(
            "trending-up",
            "No checkout orders yet. Complete a storefront order to see live sales trends.",
        ),
    )
    return _chart_card(
        "Checkout Revenue Trend",
        "Per-order and cumulative sales across recent storefront checkouts",
        chart,
        trailing=rx.badge(
            "PHP ",
            StoreSyncState.total_revenue_display,
            color_scheme="blue",
            variant="soft",
            radius="full",
        ),
    )


def top_products_chart(height: int = 250) -> rx.Component:
    """Bar chart showing top-selling products by units sold."""
    chart = rx.cond(
        StoreSyncState.top_products_chart.length() > 0,
        rx.recharts.responsive_container(
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(
                    stroke_dasharray="3 3",
                    vertical=False,
                    stroke="var(--gray-5)",
                ),
                rx.recharts.x_axis(
                    data_key="name",
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                ),
                rx.recharts.y_axis(
                    stroke="var(--gray-10)",
                    font_size=11,
                    tick_line=False,
                    axis_line=False,
                    allow_decimals=False,
                ),
                rx.recharts.graphing_tooltip(),
                rx.recharts.bar(
                    data_key="units",
                    name="Units Sold",
                    fill="#8b5cf6",
                    radius=[6, 6, 0, 0],
                    max_bar_size=44,
                ),
                data=StoreSyncState.top_products_chart,
                margin={"top": 12, "right": 12, "left": -14, "bottom": 4},
            ),
            width="100%",
            height=height,
        ),
        _empty_chart(
            "award",
            "Top-selling products will appear here automatically after customer checkouts.",
        ),
    )
    return _chart_card(
        "Top-Selling Products",
        "Units sold per product across all recorded checkouts",
        chart,
        trailing=rx.badge(
            StoreSyncState.total_units_sold,
            " sold",
            color_scheme="purple",
            variant="soft",
            radius="full",
        ),
    )
