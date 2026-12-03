"""User -> Storefront: browse active items and add them to the cart."""

from __future__ import annotations

import reflex as rx

from ..components.common import product_image, status_badge
from ..components.navbar import page_shell
from ..models import Product
from ..state.cart import CartState


def product_card(product: Product) -> rx.Component:
    """One storefront tile."""
    return rx.card(
        rx.vstack(
            product_image(
                product.image_url,
                product.name,
                width="100%",
                height="180px",
                radius="10px",
                icon_size=36,
            ),
            rx.hstack(
                rx.text(product.name, weight="bold", size="3"),
                rx.spacer(),
                status_badge(product),
                width="100%",
                align="start",
                padding_top="0.25rem",
            ),
            rx.text(product.category, size="1", color_scheme="gray"),
            rx.divider(),
            rx.hstack(
                rx.heading("PHP ", product.price.to_string(), size="5"),
                rx.spacer(),
                rx.text(
                    product.stock.to_string(),
                    " in stock",
                    size="2",
                    color_scheme="gray",
                ),
                width="100%",
                align="center",
            ),
            rx.button(
                rx.icon("shopping-cart", size=16),
                rx.cond(product.stock > 0, "Add to Cart", "Out of Stock"),
                on_click=CartState.add_to_cart(product.id),
                disabled=product.stock <= 0,
                width="100%",
            ),
            spacing="2",
            width="100%",
            align="start",
        ),
        size="1",
        width="100%",
    )


def store_page() -> rx.Component:
    """Storefront browsing screen."""
    return page_shell(
        rx.hstack(
            rx.vstack(
                rx.heading("Storefront", size="7"),
                rx.text(
                    "Browse available items and build your cart.",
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
                on_click=CartState.refresh_catalogue,
                variant="soft",
            ),
            rx.link(
                rx.button(
                    rx.icon("shopping-cart", size=16),
                    "View Cart (",
                    CartState.cart_count,
                    ")",
                ),
                href="/cart",
            ),
            width="100%",
            align="center",
            spacing="3",
            wrap="wrap",
        ),
        rx.cond(
            CartState.catalogue.length() > 0,
            rx.grid(
                rx.foreach(CartState.catalogue, product_card),
                columns=rx.breakpoints(initial="1", sm="2", md="3", lg="4", xl="5"),
                spacing="2",
                width="100%",
            ),
            rx.center(
                rx.vstack(
                    rx.icon("package-open", size=32, color="var(--gray-8)"),
                    rx.text(
                        "Nothing in the storefront right now.",
                        color_scheme="gray",
                    ),
                    align="center",
                    spacing="2",
                ),
                padding="3rem",
                width="100%",
            ),
        ),
        max_width="100%",
        padding="0.875rem 1rem",
        spacing="3",
    )
