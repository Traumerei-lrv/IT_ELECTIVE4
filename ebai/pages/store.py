"""User -> Storefront: responsive catalogue browsing with live stock sync."""

from __future__ import annotations

import reflex as rx

from ..components.common import product_image, status_badge
from ..components.navbar import page_shell
from ..models import Product
from ..state.cart import CartState
from ..state.store_sync import StoreSyncState


def _store_product_matches(product: Product) -> rx.Var[bool]:
    """Client-side reactive search & category filter over active products."""
    matches_search = (
        (CartState.search_normalized == "")
        | product.name.lower().contains(CartState.search_normalized)
        | product.category.lower().contains(CartState.search_normalized)
    )
    matches_category = (CartState.selected_category == "All") | (
        product.category == CartState.selected_category
    )
    return matches_search & matches_category


def _category_pill(category: str) -> rx.Component:
    """Selectable category chip for storefront filtering."""
    is_selected = CartState.selected_category == category
    return rx.button(
        category,
        on_click=CartState.set_selected_category(category),
        variant=rx.cond(is_selected, "solid", "soft"),
        color_scheme=rx.cond(is_selected, "blue", "gray"),
        size="1",
        radius="full",
        cursor="pointer",
        flex_shrink="0",
    )


def product_card(product: Product) -> rx.Component:
    """One responsive storefront tile with live stock and in-cart badge."""
    pid_str = product.id.to_string()
    in_cart = CartState.cart_qty_map.contains(pid_str)
    cart_qty = CartState.cart_qty_map[pid_str]

    return rx.cond(
        _store_product_matches(product),
        rx.card(
            rx.vstack(
                rx.box(
                    product_image(
                        product.image_url,
                        product.name,
                        width="100%",
                        height="180px",
                        radius="10px",
                        icon_size=36,
                    ),
                    rx.cond(
                        in_cart,
                        rx.badge(
                            "In cart: ",
                            cart_qty,
                            color_scheme="blue",
                            variant="solid",
                            radius="full",
                            position="absolute",
                            top="8px",
                            right="8px",
                        ),
                    ),
                    position="relative",
                    width="100%",
                ),
                rx.hstack(
                    rx.text(product.name, weight="bold", size="3"),
                    rx.spacer(),
                    status_badge(product),
                    width="100%",
                    align="start",
                    padding_top="0.25rem",
                    spacing="2",
                ),
                rx.text(product.category, size="1", color_scheme="gray"),
                rx.divider(),
                rx.hstack(
                    rx.heading("PHP ", product.price_display, size="4"),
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
                    cursor="pointer",
                ),
                spacing="2",
                width="100%",
                align="start",
            ),
            size="1",
            width="100%",
        ),
    )


def _store_filter_bar() -> rx.Component:
    """Responsive search input and scrollable category filter chips."""
    return rx.flex(
        rx.box(
            rx.input(
                rx.input.slot(rx.icon("search", size=15, color="var(--gray-9)")),
                placeholder="Search products...",
                default_value=CartState.search_query,
                key=CartState.search_key.to_string(),
                on_change=CartState.set_search_query,
                width="100%",
                size="2",
            ),
            width=rx.breakpoints(initial="100%", sm="280px"),
            flex_shrink="0",
        ),
        rx.hstack(
            rx.foreach(StoreSyncState.categories, _category_pill),
            spacing="2",
            align="center",
            overflow_x="auto",
            width="100%",
            padding_y="2px",
        ),
        direction=rx.breakpoints(initial="column", sm="row"),
        align=rx.breakpoints(initial="stretch", sm="center"),
        gap="0.75rem",
        width="100%",
    )


def store_page() -> rx.Component:
    """Storefront browsing screen synced live via StoreSyncState."""
    return page_shell(
        rx.flex(
            rx.vstack(
                rx.heading("Storefront", size=rx.breakpoints(initial="6", sm="7")),
                rx.text(
                    "Browse available items with live inventory availability.",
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
                    on_click=CartState.refresh_catalogue,
                    variant="soft",
                    size="2",
                    cursor="pointer",
                ),
                rx.link(
                    rx.button(
                        rx.icon("shopping-cart", size=15),
                        "Cart (",
                        CartState.cart_count,
                        ")",
                        size="2",
                        cursor="pointer",
                    ),
                    href="/cart",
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
        _store_filter_bar(),
        rx.cond(
            StoreSyncState.active_products.length() > 0,
            rx.grid(
                rx.foreach(StoreSyncState.active_products, product_card),
                columns=rx.breakpoints(initial="1", sm="2", md="3", lg="4", xl="5"),
                spacing="3",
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
        max_width="1360px",
        padding=rx.breakpoints(initial="0.9rem", sm="1.25rem", md="1.5rem"),
        spacing="4",
    )
