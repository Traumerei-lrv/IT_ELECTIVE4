"""Shared real-time state synchronized across all connected Admin & User sessions.

Uses Reflex's built-in ``rx.SharedState`` linked to a single shared token
(``"ebai-store"``). Any inventory mutation or customer checkout reloads the
authoritative SQLite snapshot into this shared state, and Reflex pushes the
minimal delta over WebSockets to every connected client automatically —
eliminating stale views and manual refreshes.
"""

from __future__ import annotations

from datetime import datetime

import reflex as rx

from .. import data
from ..models import (
    STATUS_CHART_COLORS,
    STATUS_LOW,
    STATUS_NORMAL,
    STATUS_OUT,
    STATUS_OVER,
    Order,
    Product,
    ProductSales,
    format_currency,
)

# SharedState link tokens cannot contain underscores.
SHARED_STORE_TOKEN: str = "ebai-store"


def _short_label(name: str, limit: int = 14) -> str:
    """Shorten long product names cleanly for compact chart X-axis ticks."""
    return name if len(name) <= limit else f"{name[: limit - 1]}…"


class StoreSyncState(rx.SharedState):
    """Single source of reactive truth shared across all connected sessions."""

    products: list[Product] = []
    orders: list[Order] = []
    product_sales: list[ProductSales] = []
    db_revision: int = 0
    last_synced_at: str = ""

    def sync_from_db(self, force: bool = False) -> None:
        """Load the latest snapshot from SQLite if the DB revision changed."""
        if not force and self.db_revision > 0 and self.products:
            if data.get_revision() == self.db_revision:
                return
        products, orders, sales, revision = data.snapshot()
        self.products = products
        self.orders = orders
        self.product_sales = sales
        self.db_revision = revision
        self.last_synced_at = datetime.now().strftime("%H:%M:%S")

    @rx.event
    async def connect_store(self) -> None:
        """Link the current browser session to the live shared store."""
        linked = await self._link_to(SHARED_STORE_TOKEN)
        linked.sync_from_db(force=False)

    @rx.event
    async def force_sync(self):
        """Force-reload the shared store from SQLite and broadcast to clients."""
        linked = await self._link_to(SHARED_STORE_TOKEN)
        linked.sync_from_db(force=True)
        return rx.toast.info("Synced with latest inventory data.")

    # ----- cached derived views ------------------------------------------

    @rx.var(cache=True)
    def active_products(self) -> list[Product]:
        """Non-archived items visible on the customer storefront."""
        return [p for p in self.products if not p.archived]

    @rx.var(cache=True)
    def categories(self) -> list[str]:
        """Sorted list of active product categories prefixed with 'All'."""
        unique = sorted({p.category for p in self.products if not p.archived and p.category})
        return ["All", *unique]

    @rx.var(cache=True)
    def product_stock_map(self) -> dict[str, int]:
        """Map of product ID (as string) to live purchasable stock."""
        return {str(p.id): (0 if p.archived else p.stock) for p in self.products}

    @rx.var(cache=True)
    def total_items(self) -> int:
        """Number of active (non-archived) catalogue items."""
        return sum(1 for p in self.products if not p.archived)

    @rx.var(cache=True)
    def archived_count(self) -> int:
        """Number of archived items."""
        return sum(1 for p in self.products if p.archived)

    @rx.var(cache=True)
    def in_stock_count(self) -> int:
        """Active items tagged In Stock."""
        return sum(
            1 for p in self.products if not p.archived and p.status == STATUS_NORMAL
        )

    @rx.var(cache=True)
    def low_stock_count(self) -> int:
        """Active items tagged Low Stock."""
        return sum(
            1 for p in self.products if not p.archived and p.status == STATUS_LOW
        )

    @rx.var(cache=True)
    def overstock_count(self) -> int:
        """Active items tagged Overstock."""
        return sum(
            1 for p in self.products if not p.archived and p.status == STATUS_OVER
        )

    @rx.var(cache=True)
    def out_of_stock_count(self) -> int:
        """Active items tagged Out of Stock."""
        return sum(
            1 for p in self.products if not p.archived and p.status == STATUS_OUT
        )

    @rx.var(cache=True)
    def total_units_in_stock(self) -> int:
        """Total unit count across active inventory."""
        return sum(p.stock for p in self.products if not p.archived)

    @rx.var(cache=True)
    def total_inventory_value_display(self) -> str:
        """Formatted total retail value of all active stock."""
        value = sum(p.price * p.stock for p in self.products if not p.archived)
        return format_currency(value)

    @rx.var(cache=True)
    def order_count(self) -> int:
        """Total completed customer checkouts."""
        return len(self.orders)

    @rx.var(cache=True)
    def total_units_sold(self) -> int:
        """Total item units sold across all checkouts."""
        return sum(o.item_count for o in self.orders)

    @rx.var(cache=True)
    def total_revenue_display(self) -> str:
        """Formatted cumulative sales revenue."""
        return format_currency(sum(o.total for o in self.orders))

    @rx.var(cache=True)
    def avg_order_value_display(self) -> str:
        """Formatted average checkout total."""
        if not self.orders:
            return "0.00"
        avg = sum(o.total for o in self.orders) / len(self.orders)
        return format_currency(avg)

    # ----- cached Recharts datasets --------------------------------------

    @rx.var(cache=True)
    def stock_status_chart(self) -> list[dict[str, str | int]]:
        """Donut chart dataset: active item distribution across stock tags."""
        buckets = [
            (STATUS_NORMAL, self.in_stock_count),
            (STATUS_LOW, self.low_stock_count),
            (STATUS_OVER, self.overstock_count),
            (STATUS_OUT, self.out_of_stock_count),
        ]
        return [
            {
                "name": status,
                "value": count,
                "fill": STATUS_CHART_COLORS[status],
            }
            for status, count in buckets
            if count > 0
        ]

    @rx.var(cache=True)
    def stock_levels_chart(self) -> list[dict[str, str | int]]:
        """Bar chart dataset: live stock quantity per active product."""
        active = [p for p in self.products if not p.archived][:10]
        return [
            {
                "name": _short_label(p.name, 13),
                "full_name": p.name,
                "stock": p.stock,
                "status": p.status,
                "fill": STATUS_CHART_COLORS.get(p.status, "#3b82f6"),
            }
            for p in active
        ]

    @rx.var(cache=True)
    def category_inventory_chart(self) -> list[dict[str, str | int | float]]:
        """Bar chart dataset: inventory units & retail value grouped by category."""
        totals: dict[str, dict[str, float | int]] = {}
        for p in self.products:
            if p.archived:
                continue
            bucket = totals.setdefault(
                p.category or "Uncategorized",
                {"units": 0, "value": 0.0, "items": 0},
            )
            bucket["units"] = int(bucket["units"]) + p.stock
            bucket["value"] = float(bucket["value"]) + (p.price * p.stock)
            bucket["items"] = int(bucket["items"]) + 1
        return [
            {
                "category": _short_label(cat, 14),
                "full_category": cat,
                "units": int(vals["units"]),
                "value": round(float(vals["value"]), 2),
                "items": int(vals["items"]),
            }
            for cat, vals in sorted(
                totals.items(), key=lambda kv: float(kv[1]["value"]), reverse=True
            )
        ]

    @rx.var(cache=True)
    def revenue_trend_chart(self) -> list[dict[str, str | int | float]]:
        """Area chart dataset: per-order & cumulative revenue (chronological)."""
        chronological = list(reversed(self.orders[:15]))
        running = 0.0
        rows: list[dict[str, str | int | float]] = []
        for order in chronological:
            running += order.total
            rows.append(
                {
                    "order": f"#{order.id}",
                    "revenue": round(order.total, 2),
                    "cumulative": round(running, 2),
                    "items": order.item_count,
                    "placed_at": order.placed_at,
                }
            )
        return rows

    @rx.var(cache=True)
    def top_products_chart(self) -> list[dict[str, str | int | float]]:
        """Bar chart dataset: top-selling products by units sold & revenue."""
        return [
            {
                "name": _short_label(sale.product_name, 14),
                "full_name": sale.product_name,
                "units": sale.units_sold,
                "revenue": round(sale.revenue, 2),
            }
            for sale in self.product_sales
        ]
