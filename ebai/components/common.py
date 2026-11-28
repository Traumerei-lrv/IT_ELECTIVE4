"""Small shared pieces of UI."""

from __future__ import annotations

import reflex as rx

from ..models import Product


def status_badge(product: Product) -> rx.Component:
    """The Low Stock / Overstock / In Stock / Out of Stock tag."""
    return rx.badge(
        product.status,
        color_scheme=product.status_color,
        variant="soft",
        radius="full",
    )


def stat_card(label: str, value, icon: str, color: str) -> rx.Component:
    """One summary tile on the Admin dashboard."""
    return rx.card(
        rx.hstack(
            rx.icon(icon, size=20, color="var(--" + color + "-9)"),
            rx.vstack(
                rx.text(label, size="1", color_scheme="gray"),
                rx.heading(value, size="6"),
                spacing="0",
                align="start",
            ),
            align="center",
            spacing="3",
        ),
        flex="1",
        min_width="150px",
    )
