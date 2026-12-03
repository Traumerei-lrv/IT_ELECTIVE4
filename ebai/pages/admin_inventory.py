"""Admin -> Inventory: the CRUD table, stock tags and the add/edit form."""

from __future__ import annotations

import reflex as rx

from ..components.common import product_image, stat_card, status_badge
from ..components.navbar import page_shell
from ..models import STATUS_AUTO, STATUS_LOW, STATUS_OPTIONS, STATUS_OVER, Product
from ..state.inventory import InventoryState


def item_form() -> rx.Component:
    """Add / edit dialog for a product."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(InventoryState.form_title),
            rx.dialog.description(
                "Item name, category, price and stock quantity are required.",
                size="2",
                color_scheme="gray",
            ),
            rx.vstack(
                rx.text("Item Name", size="2", weight="medium"),
                rx.input(
                    placeholder="e.g. Wireless Mouse",
                    value=InventoryState.form_name,
                    on_change=InventoryState.set_form_name,
                    width="100%",
                ),
                rx.text("Category / Description", size="2", weight="medium"),
                rx.input(
                    placeholder="e.g. Accessories",
                    value=InventoryState.form_category,
                    on_change=InventoryState.set_form_category,
                    width="100%",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Price", size="2", weight="medium"),
                        rx.input(
                            placeholder="0.00",
                            type="number",
                            value=InventoryState.form_price,
                            on_change=InventoryState.set_form_price,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Stock Quantity", size="2", weight="medium"),
                        rx.input(
                            placeholder="0",
                            type="number",
                            value=InventoryState.form_stock,
                            on_change=InventoryState.set_form_stock,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    spacing="3",
                    width="100%",
                ),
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
                rx.text("Product Photo (Optional)", size="2", weight="medium"),
                rx.hstack(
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
                                rx.icon("upload", size=15, color="var(--accent-10)"),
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
                    spacing="3",
                    align="center",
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
                    ),
                    rx.button("Save Item", on_click=InventoryState.save_item),
                    justify="end",
                    spacing="3",
                    width="100%",
                ),
                spacing="2",
                width="100%",
            ),
            max_width="520px",
        ),
        open=InventoryState.show_form,
    )


def product_row(product: Product) -> rx.Component:
    """One row of the inventory table."""
    return rx.table.row(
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
                        rx.badge("Archived", color_scheme="gray", variant="surface"),
                    ),
                    spacing="1",
                    align="start",
                ),
                align="center",
                spacing="3",
            )
        ),
        rx.table.cell(rx.text(product.category, size="2", color_scheme="gray")),
        rx.table.cell(rx.text("PHP ", product.price.to_string(), size="2")),
        rx.table.cell(rx.text(product.stock.to_string(), weight="medium")),
        rx.table.cell(status_badge(product)),
        rx.table.cell(
            rx.hstack(
                rx.select(
                    [STATUS_AUTO, STATUS_LOW, STATUS_OVER],
                    value=product.manual_status,
                    on_change=lambda value: InventoryState.tag_item(product.id, value),
                    size="1",
                    width="115px",
                ),
                rx.button(
                    rx.icon("pencil", size=14),
                    on_click=InventoryState.open_edit_form(product.id),
                    size="1",
                    variant="soft",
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
                ),
                rx.button(
                    rx.icon("trash-2", size=14),
                    on_click=InventoryState.delete_item(product.id),
                    size="1",
                    variant="soft",
                    color_scheme="red",
                ),
                spacing="2",
                align="center",
            )
        ),
    )


def admin_inventory_page() -> rx.Component:
    """Admin inventory management screen."""
    return page_shell(
        rx.hstack(
            rx.vstack(
                rx.heading("Inventory", size="7"),
                rx.text(
                    "Add, edit, tag and archive stock items.",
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
                on_click=InventoryState.refresh,
                variant="soft",
            ),
            rx.button(
                rx.icon("plus", size=16),
                "Add Item",
                on_click=InventoryState.open_add_form,
            ),
            width="100%",
            align="center",
            spacing="3",
            wrap="wrap",
        ),
        rx.hstack(
            stat_card("Active Items", InventoryState.total_items, "package", "blue"),
            stat_card(
                "Low Stock", InventoryState.low_stock_count, "trending-down", "orange"
            ),
            stat_card(
                "Overstock", InventoryState.overstock_count, "trending-up", "purple"
            ),
            stat_card("Orders", InventoryState.order_count, "receipt-text", "green"),
            width="100%",
            spacing="3",
            wrap="wrap",
        ),
        rx.card(
            rx.cond(
                InventoryState.products.length() > 0,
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
                    rx.table.body(rx.foreach(InventoryState.products, product_row)),
                    variant="surface",
                    width="100%",
                ),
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
            ),
            width="100%",
        ),
        item_form(),
    )
