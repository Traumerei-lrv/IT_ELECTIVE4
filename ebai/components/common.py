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
