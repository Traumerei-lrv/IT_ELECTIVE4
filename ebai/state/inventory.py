"""Admin inventory management: CRUD, stock tags and the order log."""

from __future__ import annotations

import math
from pathlib import Path
import uuid

import reflex as rx

from .. import data
from ..models import (
    STATUS_AUTO,
    STATUS_LOW,
    STATUS_OVER,
    Order,
    Product,
)
from .auth import AuthState


class InventoryState(AuthState):
    """Business logic behind the Admin dashboard."""

    products: list[Product] = []
    orders: list[Order] = []

    # Add / edit form.
    show_form: bool = False
    editing_id: int = 0
    form_name: str = ""
    form_category: str = ""
    form_price: str = ""
    form_stock: str = ""
    form_status: str = STATUS_AUTO
    form_image: str = ""
    form_error: str = ""

    @rx.var
    def form_title(self) -> str:
        """Heading for the add/edit form."""
        return "Edit Item" if self.editing_id > 0 else "Add New Item"

    @rx.var
    def total_items(self) -> int:
        """How many active items are in the catalogue."""
        return len([p for p in self.products if not p.archived])

    @rx.var
    def low_stock_count(self) -> int:
        """How many active items carry the Low Stock tag."""
        return len(
            [p for p in self.products if not p.archived and p.status == STATUS_LOW]
        )

    @rx.var
    def overstock_count(self) -> int:
        """How many active items carry the Overstock tag."""
        return len(
            [p for p in self.products if not p.archived and p.status == STATUS_OVER]
        )

    @rx.var
    def order_count(self) -> int:
        """How many checkouts have been recorded."""
        return len(self.orders)

    @rx.event
    def refresh(self):
        """Re-read the shared store. Runs on page load and after every write."""
        self.products = data.list_products(include_archived=True)
        self.orders = data.list_orders()

    @rx.event
    def load_admin(self):
        """on_load for Admin routes: guard first, then load data."""
        guard = self.require_admin()
        if guard is not None:
            return guard
        self.refresh()

    # ----- form handling -------------------------------------------------

    @rx.event
    def open_add_form(self):
        """Clear the form and open it for a new item."""
        self.editing_id = 0
        self.form_name = ""
        self.form_category = ""
        self.form_price = ""
        self.form_stock = ""
        self.form_status = STATUS_AUTO
        self.form_image = ""
        self.form_error = ""
        self.show_form = True
        return rx.clear_selected_files("product_photo")

    @rx.event
    def open_edit_form(self, product_id: int):
        """Load an existing item into the form."""
        product = data.get_product(product_id)
        if product is None:
            return rx.toast.error("That item no longer exists.")
        self.editing_id = product.id
        self.form_name = product.name
        self.form_category = product.category
        self.form_price = f"{product.price:.2f}"
        self.form_stock = str(product.stock)
        self.form_status = product.manual_status
        self.form_image = product.image_url
        self.form_error = ""
        self.show_form = True
        return rx.clear_selected_files("product_photo")

    @rx.event
    def close_form(self):
        """Dismiss the form without saving."""
        self.show_form = False
        self.form_error = ""
        return rx.clear_selected_files("product_photo")

    @rx.event
    async def handle_photo_upload(self, files: list[rx.UploadFile]):
        """Validate and save an uploaded product photo into Reflex's upload dir."""
        if not files:
            return
        file = files[0]
        raw_name = file.filename or file.name or ""
        ext = Path(raw_name).suffix.lower()
        allowed = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
        if ext not in allowed:
            return [
                rx.clear_selected_files("product_photo"),
                rx.toast.error("Please upload a PNG, JPG, WebP, or GIF image."),
            ]

        upload_data = await file.read()
        if len(upload_data) > 5 * 1024 * 1024:
            return [
                rx.clear_selected_files("product_photo"),
                rx.toast.error("Image must be 5 MB or smaller."),
            ]

        upload_dir = rx.get_upload_dir()
        upload_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"prod_{uuid.uuid4().hex[:12]}{ext}"
        (upload_dir / stored_name).write_bytes(upload_data)

        self.form_image = stored_name
        return [
            rx.clear_selected_files("product_photo"),
            rx.toast.success("Product photo uploaded."),
        ]

    @rx.event
    def clear_photo(self):
        """Remove the currently attached product photo from the form."""
        self.form_image = ""
        return rx.clear_selected_files("product_photo")

    @rx.event
    def set_form_name(self, value: str):
        """Track the name input."""
        self.form_name = value

    @rx.event
    def set_form_category(self, value: str):
        """Track the category input."""
        self.form_category = value

    @rx.event
    def set_form_price(self, value: str):
        """Track the price input."""
        self.form_price = value

    @rx.event
    def set_form_stock(self, value: str):
        """Track the stock input."""
        self.form_stock = value

    @rx.event
    def set_form_status(self, value: str):
        """Track the stock-tag dropdown."""
        self.form_status = value

    def _validate_form(self) -> tuple[bool, str, float, int]:
        """Check the form fields, returning (ok, message, price, stock)."""
        if not self.form_name.strip():
            return False, "Item name is required.", 0.0, 0
        if not self.form_category.strip():
            return False, "Category/description is required.", 0.0, 0
        try:
            price = float(self.form_price)
        except ValueError:
            return False, "Price must be a number.", 0.0, 0
        if not math.isfinite(price) or price < 0:
            return False, "Price must be a non-negative finite number.", 0.0, 0
        try:
            stock = int(self.form_stock)
        except ValueError:
            return False, "Stock quantity must be a whole number.", 0.0, 0
        if stock < 0:
            return False, "Stock quantity cannot be negative.", 0.0, 0
        return True, "", price, stock

    @rx.event
    def save_item(self):
        """Create or update an item from the form."""
        ok, message, price, stock = self._validate_form()
        if not ok:
            self.form_error = message
            return rx.toast.error(message)

        if self.editing_id > 0:
            data.update_product(
                self.editing_id,
                self.form_name.strip(),
                self.form_category.strip(),
                price,
                stock,
                self.form_status,
                self.form_image,
            )
            toast = rx.toast.success(f"Updated {self.form_name.strip()}.")
        else:
            data.add_product(
                self.form_name.strip(),
                self.form_category.strip(),
                price,
                stock,
                self.form_status,
                self.form_image,
            )
            toast = rx.toast.success(f"Added {self.form_name.strip()}.")

        self.show_form = False
        self.form_error = ""
        self.refresh()
        return toast

    # ----- row actions ---------------------------------------------------

    @rx.event
    def tag_item(self, product_id: int, status: str):
        """Flag an item Low Stock / Overstock, or return it to Auto."""
        data.set_manual_status(product_id, status)
        self.refresh()
        label = "automatic tagging" if status == STATUS_AUTO else status
        return rx.toast.info(f"Set to {label}.")

    @rx.event
    def toggle_archive(self, product_id: int):
        """Archive an item out of the storefront, or restore it."""
        product = data.get_product(product_id)
        if product is None:
            return rx.toast.error("That item no longer exists.")
        data.set_archived(product_id, not product.archived)
        self.refresh()
        if product.archived:
            return rx.toast.success(f"{product.name} restored to the storefront.")
        return rx.toast.info(f"{product.name} archived.")

    @rx.event
    def delete_item(self, product_id: int):
        """Remove an item from the catalogue entirely."""
        product = data.get_product(product_id)
        data.delete_product(product_id)
        self.refresh()
        name = product.name if product is not None else "Item"
        return rx.toast.warning(f"{name} deleted.")
