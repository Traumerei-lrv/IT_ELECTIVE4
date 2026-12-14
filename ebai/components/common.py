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
        white_space="nowrap",
    )


def stat_card(label: str, value, icon: str, color: str) -> rx.Component:
    """One responsive KPI tile on Admin dashboards."""
    return rx.card(
        rx.hstack(
            rx.center(
                rx.icon(icon, size=18, color=f"var(--{color}-10)"),
                width="38px",
                height="38px",
                border_radius="10px",
                background=f"var(--{color}-3)",
                flex_shrink="0",
            ),
            rx.vstack(
                rx.text(label, size="1", color_scheme="gray", trim="normal"),
                rx.heading(
                    value,
                    size=rx.breakpoints(initial="4", sm="5"),
                    trim="normal",
                    overflow="hidden",
                    text_overflow="ellipsis",
                    white_space="nowrap",
                    width="100%",
                ),
                spacing="0",
                align="start",
                min_width="0",
                flex="1",
            ),
            align="center",
            spacing="3",
            width="100%",
        ),
        width="100%",
        padding=["0.75rem", "1rem"],
    )


def resolve_image_src(image_url: rx.Var[str]) -> rx.Var[str]:
    """Resolve static '/products/...' assets vs uploaded files in rx.get_upload_dir()."""
    return rx.cond(
        image_url.startswith("/")
        | image_url.startswith("http://")
        | image_url.startswith("https://"),
        image_url,
        rx.get_upload_url(image_url),
    )


def product_image(
    image_url: rx.Var[str],
    alt: rx.Var[str] | str = "Product photo",
    *,
    width: str = "100%",
    height: str = "180px",
    radius: str = "10px",
    icon_size: int = 32,
) -> rx.Component:
    """Render a product photo with a clean placeholder fallback when empty."""
    return rx.cond(
        image_url != "",
        rx.image(
            src=resolve_image_src(image_url),
            alt=alt,
            width=width,
            height=height,
            object_fit="cover",
            border_radius=radius,
            background="var(--gray-3)",
            flex_shrink="0",
            display="block",
        ),
        rx.center(
            rx.icon("package", size=icon_size, color="var(--gray-8)"),
            width=width,
            height=height,
            border_radius=radius,
            background="var(--gray-3)",
            border="1px dashed var(--gray-6)",
            flex_shrink="0",
        ),
    )
