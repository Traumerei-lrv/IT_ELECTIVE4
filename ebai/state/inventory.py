"""Admin inventory management: CRUD, stock tags, filters, and live sync."""

from __future__ import annotations

import math
from pathlib import Path
import uuid

import reflex as rx

from .. import data
from ..models import STATUS_AUTO
from .auth import AuthState
from .store_sync import SHARED_STORE_TOKEN, StoreSyncState


class InventoryState(rx.State):
    """Per-session Admin UI controls, search filters, and add/edit modal state.

    Product and order collections live in ``StoreSyncState`` (shared across all
    clients) rather than being duplicated per session. Text inputs in the
    add/edit dialog submit via ``rx.form`` to avoid per-keystroke round-trips.
    """

    # Add / edit dialog state.
    show_form: bool = False
    editing_id: int = 0
    form_session_key: int = 0
    form_name: str = ""
    form_category: str = ""
    form_price: str = ""
    form_stock: str = ""
    form_status: str = STATUS_AUTO
    form_image: str = ""
    form_error: str = ""

    # Admin table search & filter state.
    search_query: str = ""
    search_key: int = 0
    status_filter: str = "All"
    show_archived: bool = True

    @rx.var(cache=True)
    def form_title(self) -> str:
        """Heading for the add/edit form."""
        return "Edit Item" if self.editing_id > 0 else "Add New Item"

    @rx.var(cache=True)
    def form_key(self) -> str:
        """Unique key to reset uncontrolled form inputs when opening the modal."""
        return f"item-form-{self.form_session_key}"

    @rx.var(cache=True)
    def search_normalized(self) -> str:
        """Lowercased, trimmed search query for client-side reactive filtering."""
        return self.search_query.strip().lower()

    async def _require_admin(self):
        auth = await self.get_state(AuthState)
        return auth.check_admin_guard()

    async def _broadcast_sync(self, force: bool = True) -> None:
        """Push the latest SQLite state to all linked Admin and User sessions."""
        shared = await self.get_state(StoreSyncState)
        linked = await shared._link_to(SHARED_STORE_TOKEN)
        linked.sync_from_db(force=force)

    @rx.event
    async def load_admin(self):
        """on_load for Admin routes: guard first, then attach to live SharedState."""
        guard = await self._require_admin()
        if guard is not None:
            return guard
        await self._broadcast_sync(force=False)

    @rx.event
    async def refresh(self):
        """Force-sync the shared store from SQLite."""
        guard = await self._require_admin()
        if guard is not None:
            return guard
        await self._broadcast_sync(force=True)
        return rx.toast.info("Inventory synced.")

    # ----- filtering -----------------------------------------------------

    @rx.event(debounce=220)
    def set_search_query(self, value: str):
        """Debounced search filter for the Admin inventory view."""
        self.search_query = value

    @rx.event
    def set_status_filter(self, value: str):
        """Filter inventory rows by stock status tag."""
        self.status_filter = value

    @rx.event
    def set_show_archived(self, value: bool):
        """Toggle visibility of archived items in Admin inventory."""
        self.show_archived = value

    @rx.event
    def reset_filters(self):
        """Clear all Admin search and status filters."""
        self.search_query = ""
        self.search_key += 1
        self.status_filter = "All"
        self.show_archived = True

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
        self.form_session_key += 1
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
        self.form_session_key += 1
        self.show_form = True
        return rx.clear_selected_files("product_photo")

    @rx.event
    def close_form(self):
        """Dismiss the form without saving."""
        self.show_form = False
        self.form_error = ""
        return rx.clear_selected_files("product_photo")

    @rx.event
    def handle_dialog_open_change(self, is_open: bool):
        """Sync modal open state when dismissed via Esc or backdrop click."""
        if not is_open:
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
    def set_form_status(self, value: str):
        """Track the stock-tag dropdown."""
        self.form_status = value

    def _validate_fields(
        self, raw_name: str, raw_category: str, raw_price: str, raw_stock: str
    ) -> tuple[bool, str, float, int]:
        """Validate submitted fields, returning (ok, message, price, stock)."""
        if not raw_name.strip():
            return False, "Item name is required.", 0.0, 0
        if not raw_category.strip():
            return False, "Category/description is required.", 0.0, 0
        try:
            price = float(raw_price)
        except ValueError:
            return False, "Price must be a number.", 0.0, 0
        if not math.isfinite(price) or price < 0:
            return False, "Price must be a non-negative finite number.", 0.0, 0
        try:
            stock = int(raw_stock)
        except ValueError:
            return False, "Stock quantity must be a whole number.", 0.0, 0
        if stock < 0:
            return False, "Stock quantity cannot be negative.", 0.0, 0
        return True, "", price, stock

    @rx.event
    async def save_item_form(self, form_data: dict[str, str]):
        """Create or update an item from the uncontrolled modal form."""
        guard = await self._require_admin()
        if guard is not None:
            return guard

        raw_name = str(form_data.get("name", ""))
        raw_category = str(form_data.get("category", ""))
        raw_price = str(form_data.get("price", ""))
        raw_stock = str(form_data.get("stock", ""))

        ok, message, price, stock = self._validate_fields(
            raw_name, raw_category, raw_price, raw_stock
        )
        if not ok:
            self.form_error = message
            return rx.toast.error(message)

        clean_name = raw_name.strip()
        clean_category = raw_category.strip()

        if self.editing_id > 0:
            data.update_product(
                self.editing_id,
                clean_name,
                clean_category,
                price,
                stock,
                self.form_status,
                self.form_image,
            )
            toast = rx.toast.success(f"Updated {clean_name}.")
        else:
            data.add_product(
                clean_name,
                clean_category,
                price,
                stock,
                self.form_status,
                self.form_image,
            )
            toast = rx.toast.success(f"Added {clean_name}.")

        self.show_form = False
        self.form_error = ""
        await self._broadcast_sync(force=True)
        return toast

    # ----- row actions ---------------------------------------------------

    @rx.event
    async def tag_item(self, product_id: int, status: str):
        """Flag an item Low Stock / Overstock, or return it to Auto."""
        guard = await self._require_admin()
        if guard is not None:
            return guard
        data.set_manual_status(product_id, status)
        await self._broadcast_sync(force=True)
        label = "automatic tagging" if status == STATUS_AUTO else status
        return rx.toast.info(f"Set to {label}.")

    @rx.event
    async def toggle_archive(self, product_id: int):
        """Archive an item out of the storefront, or restore it."""
        guard = await self._require_admin()
        if guard is not None:
            return guard
        product = data.get_product(product_id)
        if product is None:
            await self._broadcast_sync(force=True)
            return rx.toast.error("That item no longer exists.")
        data.set_archived(product_id, not product.archived)
        await self._broadcast_sync(force=True)
        if product.archived:
            return rx.toast.success(f"{product.name} restored to the storefront.")
        return rx.toast.info(f"{product.name} archived.")

    @rx.event
    async def delete_item(self, product_id: int):
        """Remove an item from the catalogue entirely."""
        guard = await self._require_admin()
        if guard is not None:
            return guard
        product = data.get_product(product_id)
        data.delete_product(product_id)
        await self._broadcast_sync(force=True)
        name = product.name if product is not None else "Item"
        return rx.toast.warning(f"{name} deleted.")
