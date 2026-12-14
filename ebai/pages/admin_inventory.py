"""Admin -> Inventory: KPIs, live charts, filters, CRUD table/cards, and add/edit form."""

from __future__ import annotations

import reflex as rx

from ..components.charts import stock_health_chart, stock_levels_chart
from ..components.common import product_image, stat_card, status_badge
from ..components.navbar import page_shell
from ..models import (
    STATUS_AUTO,
    STATUS_FILTER_OPTIONS,
    STATUS_LOW,
    STATUS_OPTIONS,
    STATUS_OVER,
    Product,
)
from ..state.inventory import InventoryState
from ..state.store_sync import StoreSyncState


def _product_matches_filters(product: Product) -> rx.Var[bool]:
    """Client-side reactive filter predicate over shared products."""
    matches_search = (
        (InventoryState.search_normalized == "")
        | product.name.lower().contains(InventoryState.search_normalized)
        | product.category.lower().contains(InventoryState.search_normalized)
    )
    matches_status = (InventoryState.status_filter == "All") | (
        product.status == InventoryState.status_filter
    )
    matches_archive = InventoryState.show_archived | (~product.archived)
    return matches_search & matches_status & matches_archive


def item_form() -> rx.Component:
    """Responsive add / edit dialog using uncontrolled inputs for zero typing lag."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(InventoryState.form_title),
            rx.dialog.description(
                "Item name, category, price and stock quantity are required.",
                size="2",
                color_scheme="gray",
            ),
            rx.form(
                rx.vstack(
                    rx.vstack(
                        rx.text("Item Name", size="2", weight="medium"),
                        rx.input(
                            name="name",
                            placeholder="e.g. Wireless Mouse",
                            default_value=InventoryState.form_name,
                            required=True,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Category / Description", size="2", weight="medium"),
                        rx.input(
                            name="category",
                            placeholder="e.g. Accessories",
                            default_value=InventoryState.form_category,
                            required=True,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.flex(
                        rx.vstack(
                            rx.text("Price (PHP)", size="2", weight="medium"),
                            rx.input(
                                name="price",
                                placeholder="0.00",
                                type="number",
                                step="0.01",
                                min="0",
                                default_value=InventoryState.form_price,
                                required=True,
                                width="100%",
                            ),
                            spacing="1",
                            width="100%",
                            flex="1",
                        ),
                        rx.vstack(
                            rx.text("Stock Quantity", size="2", weight="medium"),
                            rx.input(
                                name="stock",
                                placeholder="0",
                                type="number",
                                step="1",
                                min="0",
                                default_value=InventoryState.form_stock,
                                required=True,
                                width="100%",
                            ),
                            spacing="1",
                            width="100%",
                            flex="1",
                        ),
                        direction=rx.breakpoints(initial="column", sm="row"),
                        gap="0.75rem",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Stock Tag", size="2", weight="medium"),
                        rx.select(
                            STATUS_OPTIONS,
                            value=InventoryState.form_status,
                            on_change=InventoryState.set_form_status,
                            width="100%",
                        ),
                        rx.text(
                            "Auto tags the item from its stock count; "
                            "Low Stock and Overstock override it.",
                            size="1",
                            color_scheme="gray",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Product Photo (Optional)", size="2", weight="medium"),
                        rx.flex(
                            product_image(
                                InventoryState.form_image,
                                "Preview",
                                width="72px",
                                height="72px",
                                radius="10px",
                                icon_size=24,
                            ),
                            rx.vstack(
                                rx.upload(
                                    rx.hstack(
                                        rx.icon(
                                            "upload", size=15, color="var(--accent-10)"
                                        ),
                                        rx.text(
                                            "Click or drop photo (PNG, JPG, WebP)",
                                            size="2",
                                            color="var(--gray-11)",
                                        ),
                                        align="center",
                                        justify="center",
                                        spacing="2",
                                        width="100%",
                                    ),
                                    id="product_photo",
                                    accept={
                                        "image/png": [".png"],
                                        "image/jpeg": [".jpg", ".jpeg"],
                                        "image/webp": [".webp"],
                                        "image/gif": [".gif"],
                                    },
                                    max_files=1,
                                    multiple=False,
                                    on_drop=InventoryState.handle_photo_upload(
                                        rx.upload_files(upload_id="product_photo")
                                    ),
                                    border="1px dashed var(--accent-7)",
                                    border_radius="8px",
                                    padding="0.7rem 0.9rem",
                                    width="100%",
                                    cursor="pointer",
                                    background="var(--accent-2)",
                                    _hover={"background": "var(--accent-3)"},
                                ),
                                rx.cond(
                                    InventoryState.form_image != "",
                                    rx.button(
                                        rx.icon("x", size=13),
                                        "Remove photo",
                                        on_click=InventoryState.clear_photo,
                                        size="1",
                                        variant="ghost",
                                        color_scheme="red",
                                        type="button",
                                    ),
                                ),
                                spacing="2",
                                align="start",
                                flex="1",
                                width="100%",
                            ),
                            direction=rx.breakpoints(initial="column", sm="row"),
                            align=rx.breakpoints(initial="start", sm="center"),
                            gap="0.75rem",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.cond(
                        InventoryState.form_error != "",
                        rx.callout(
                            InventoryState.form_error,
                            icon="triangle_alert",
                            color_scheme="red",
                            size="1",
                            width="100%",
                        ),
                    ),
                    rx.hstack(
                        rx.button(
                            "Cancel",
                            on_click=InventoryState.close_form,
                            variant="soft",
                            color_scheme="gray",
                            type="button",
                            cursor="pointer",
                        ),
                        rx.button(
                            "Save Item",
                            type="submit",
                            cursor="pointer",
                        ),
                        justify="end",
                        spacing="3",
                        width="100%",
                        padding_top="0.25rem",
                    ),
                    spacing="3",
                    width="100%",
                ),
                key=InventoryState.form_key,
                on_submit=InventoryState.save_item_form,
                width="100%",
            ),
            max_width="520px",
            width="calc(100vw - 2rem)",
            max_height="90vh",
            overflow_y="auto",
        ),
        open=InventoryState.show_form,
        on_open_change=InventoryState.handle_dialog_open_change,
    )


def product_row(product: Product) -> rx.Component:
    """One desktop table row of the inventory table."""
    return rx.cond(
        _product_matches_filters(product),
        rx.table.row(
            rx.table.cell(
                rx.hstack(
                    product_image(
                        product.image_url,
                        product.name,
                        width="44px",
                        height="44px",
                        radius="8px",
                        icon_size=18,
                    ),
                    rx.vstack(
                        rx.text(product.name, weight="medium"),
                        rx.cond(
                            product.archived,
                            rx.badge(
                                "Archived", color_scheme="gray", variant="surface"
                            ),
                        ),
                        spacing="1",
                        align="start",
                    ),
                    align="center",
                    spacing="3",
                )
            ),
            rx.table.cell(rx.text(product.category, size="2", color_scheme="gray")),
            rx.table.cell(
                rx.text("PHP ", product.price_display, size="2", white_space="nowrap")
            ),
            rx.table.cell(rx.text(product.stock.to_string(), weight="medium")),
            rx.table.cell(status_badge(product)),
            rx.table.cell(
                rx.hstack(
                    rx.select(
                        [STATUS_AUTO, STATUS_LOW, STATUS_OVER],
                        value=product.manual_status,
                        on_change=lambda value: InventoryState.tag_item(
                            product.id, value
                        ),
                        size="1",
                        width="110px",
                    ),
                    rx.button(
                        rx.icon("pencil", size=14),
                        on_click=InventoryState.open_edit_form(product.id),
                        size="1",
                        variant="soft",
                        cursor="pointer",
                        aria_label="Edit item",
                    ),
                    rx.button(
                        rx.cond(
                            product.archived,
                            rx.icon("archive-restore", size=14),
                            rx.icon("archive", size=14),
                        ),
                        on_click=InventoryState.toggle_archive(product.id),
                        size="1",
                        variant="soft",
                        color_scheme="amber",
                        cursor="pointer",
                        aria_label="Archive or restore item",
                    ),
                    rx.button(
                        rx.icon("trash-2", size=14),
                        on_click=InventoryState.delete_item(product.id),
                        size="1",
                        variant="soft",
                        color_scheme="red",
                        cursor="pointer",
                        aria_label="Delete item",
                    ),
                    spacing="2",
                    align="center",
                )
            ),
        ),
    )


def product_mobile_card(product: Product) -> rx.Component:
    """Touch-friendly mobile/tablet inventory card."""
    return rx.cond(
        _product_matches_filters(product),
        rx.card(
            rx.vstack(
                rx.hstack(
                    product_image(
                        product.image_url,
                        product.name,
                        width="56px",
                        height="56px",
                        radius="10px",
                        icon_size=20,
                    ),
                    rx.vstack(
                        rx.hstack(
                            rx.text(product.name, weight="bold", size="3"),
                            rx.spacer(),
                            status_badge(product),
                            width="100%",
                            align="center",
                            spacing="2",
                        ),
                        rx.hstack(
                            rx.text(product.category, size="1", color_scheme="gray"),
                            rx.cond(
                                product.archived,
                                rx.badge(
                                    "Archived",
                                    color_scheme="gray",
                                    variant="surface",
                                    size="1",
                                ),
                            ),
                            align="center",
                            spacing="2",
                        ),
                        spacing="1",
                        align="start",
                        flex="1",
                        min_width="0",
                    ),
                    width="100%",
                    align="center",
                    spacing="3",
                ),
                rx.divider(),
                rx.hstack(
                    rx.vstack(
                        rx.text("Price", size="1", color_scheme="gray"),
                        rx.text("PHP ", product.price_display, size="2", weight="bold"),
                        spacing="0",
                        align="start",
                    ),
                    rx.spacer(),
                    rx.vstack(
                        rx.text("Stock", size="1", color_scheme="gray"),
                        rx.text(
                            product.stock.to_string(),
                            " units",
                            size="2",
                            weight="bold",
                        ),
                        spacing="0",
                        align="end",
                    ),
                    width="100%",
                    align="center",
                ),
                rx.hstack(
                    rx.select(
                        [STATUS_AUTO, STATUS_LOW, STATUS_OVER],
                        value=product.manual_status,
                        on_change=lambda value: InventoryState.tag_item(
                            product.id, value
                        ),
                        size="2",
                        flex="1",
                    ),
                    rx.button(
                        rx.icon("pencil", size=15),
                        on_click=InventoryState.open_edit_form(product.id),
                        size="2",
                        variant="soft",
                        cursor="pointer",
                        aria_label="Edit item",
                    ),
                    rx.button(
                        rx.cond(
                            product.archived,
                            rx.icon("archive-restore", size=15),
                            rx.icon("archive", size=15),
                        ),
                        on_click=InventoryState.toggle_archive(product.id),
                        size="2",
                        variant="soft",
                        color_scheme="amber",
                        cursor="pointer",
                        aria_label="Archive or restore item",
                    ),
                    rx.button(
                        rx.icon("trash-2", size=15),
                        on_click=InventoryState.delete_item(product.id),
                        size="2",
                        variant="soft",
                        color_scheme="red",
                        cursor="pointer",
                        aria_label="Delete item",
                    ),
                    width="100%",
                    spacing="2",
                    align="center",
                ),
                spacing="3",
                width="100%",
            ),
            width="100%",
            padding="0.9rem",
        ),
    )


def _filter_bar() -> rx.Component:
    """Responsive search and status filter toolbar for Admin inventory."""
    return rx.card(
        rx.flex(
            rx.box(
                rx.input(
                    rx.input.slot(rx.icon("search", size=15, color="var(--gray-9)")),
                    placeholder="Search by name or category...",
                    default_value=InventoryState.search_query,
                    key=InventoryState.search_key.to_string(),
                    on_change=InventoryState.set_search_query,
                    width="100%",
                    size="2",
                ),
                flex="1",
                min_width="200px",
                width="100%",
            ),
            rx.hstack(
                rx.select(
                    STATUS_FILTER_OPTIONS,
                    value=InventoryState.status_filter,
                    on_change=InventoryState.set_status_filter,
                    size="2",
                    width="140px",
                ),
                rx.hstack(
                    rx.switch(
                        checked=InventoryState.show_archived,
                        on_change=InventoryState.set_show_archived,
                        size="1",
                    ),
                    rx.text("Archived", size="2", color_scheme="gray"),
                    align="center",
                    spacing="2",
                    white_space="nowrap",
                ),
                rx.cond(
                    (InventoryState.search_query != "")
                    | (InventoryState.status_filter != "All")
                    | (~InventoryState.show_archived),
                    rx.button(
                        "Reset",
                        on_click=InventoryState.reset_filters,
                        size="2",
                        variant="ghost",
                        color_scheme="gray",
                        cursor="pointer",
                    ),
                ),
                align="center",
                spacing="3",
                wrap="wrap",
            ),
            direction=rx.breakpoints(initial="column", md="row"),
            align=rx.breakpoints(initial="stretch", md="center"),
            gap="0.75rem",
            width="100%",
        ),
        width="100%",
        padding="0.85rem 1rem",
    )


def admin_inventory_page() -> rx.Component:
    """Admin inventory management screen synced in real time."""
    return page_shell(
        rx.flex(
            rx.vstack(
                rx.heading("Inventory", size=rx.breakpoints(initial="6", sm="7")),
                rx.text(
                    "Add, edit, tag, and archive stock items — synced live with storefront checkouts.",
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
                rx.button(
                    rx.icon("plus", size=15),
                    "Add Item",
                    on_click=InventoryState.open_add_form,
                    size="2",
                    cursor="pointer",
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
            stat_card("Active Items", StoreSyncState.total_items, "package", "blue"),
            stat_card(
                "Low Stock", StoreSyncState.low_stock_count, "trending-down", "orange"
            ),
            stat_card(
                "Overstock", StoreSyncState.overstock_count, "trending-up", "purple"
            ),
            stat_card("Orders", StoreSyncState.order_count, "receipt-text", "green"),
            columns=rx.breakpoints(initial="2", lg="4"),
            spacing="3",
            width="100%",
        ),
        rx.grid(
            stock_health_chart(height=205),
            stock_levels_chart(height=235),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        _filter_bar(),
        rx.cond(
            StoreSyncState.products.length() > 0,
            rx.fragment(
                # Desktop & large tablet table view.
                rx.card(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    rx.table.column_header_cell("Item"),
                                    rx.table.column_header_cell("Category"),
                                    rx.table.column_header_cell("Price"),
                                    rx.table.column_header_cell("Stock"),
                                    rx.table.column_header_cell("Status"),
                                    rx.table.column_header_cell("Actions"),
                                )
                            ),
                            rx.table.body(
                                rx.foreach(StoreSyncState.products, product_row)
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
                # Mobile & small tablet card stack view.
                rx.vstack(
                    rx.foreach(StoreSyncState.products, product_mobile_card),
                    width="100%",
                    spacing="3",
                    display=["flex", "flex", "none"],
                ),
            ),
            rx.card(
                rx.center(
                    rx.vstack(
                        rx.icon("package-open", size=32, color="var(--gray-8)"),
                        rx.text(
                            "No items yet. Add your first product.",
                            color_scheme="gray",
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
        item_form(),
    )
