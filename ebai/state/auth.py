"""Authentication and role-based access control."""

from __future__ import annotations

import reflex as rx

from ..models import ROLE_ADMIN, ROLE_USER, Account

# Demo accounts. Swap for a database later if needed.
ACCOUNTS: dict[str, Account] = {
    "admin": Account(username="admin", password="admin123", role=ROLE_ADMIN),
    "user": Account(username="user", password="user123", role=ROLE_USER),
}


class AuthState(rx.State):
    """Holds the active session and guards protected routes.

    Isolated from product/cart substates so auth checks stay lightweight, and
    the login form uses uncontrolled submission (zero keystroke round-trips).
    """

    username: str = ""
    role: str = ""
    error: str = ""

    @rx.var(cache=True)
    def is_logged_in(self) -> bool:
        """Whether a session is active."""
        return self.username != ""

    @rx.var(cache=True)
    def is_admin(self) -> bool:
        """Whether the active session is an Admin."""
        return self.role == ROLE_ADMIN

    @rx.var(cache=True)
    def is_user(self) -> bool:
        """Whether the active session is a regular User."""
        return self.role == ROLE_USER

    @rx.var
    def current_path(self) -> str:
        """The route currently shown, used to highlight the active menu item."""
        return self.router.url.path

    @rx.var(cache=True)
    def home_route(self) -> str:
        """Where the active role belongs."""
        if self.is_admin:
            return "/admin"
        if self.is_user:
            return "/store"
        return "/"

    def check_admin_guard(self):
        """Return a redirect/toast event spec if the session is not an Admin."""
        if not self.is_logged_in:
            return rx.redirect("/login")
        if not self.is_admin:
            return [
                rx.toast.error("Admins only."),
                rx.redirect("/store"),
            ]
        return None

    def check_user_guard(self):
        """Return a redirect event spec if the session is not a regular User."""
        if not self.is_logged_in:
            return rx.redirect("/login")
        if not self.is_user:
            return rx.redirect("/admin")
        return None

    @rx.event
    def clear_error(self):
        """Dismiss any visible authentication error."""
        self.error = ""

    @rx.event
    def submit_login(self, form_data: dict[str, str]):
        """Validate credentials submitted from the uncontrolled login form."""
        raw_user = str(form_data.get("username", "")).strip().lower()
        raw_pass = str(form_data.get("password", ""))
        account = ACCOUNTS.get(raw_user)
        if account is None or account.password != raw_pass:
            self.error = "Invalid username or password."
            return rx.toast.error(self.error)

        self.username = account.username
        self.role = account.role
        self.error = ""
        return [
            rx.toast.success(f"Welcome back, {self.username}!"),
            rx.redirect(self.home_route),
        ]

    @rx.event
    async def logout(self):
        """Clear the active session and any local cart, returning to /login."""
        from .cart import CartState

        self.username = ""
        self.role = ""
        self.error = ""
        cart_state = await self.get_state(CartState)
        cart_state.cart = []
        return [rx.toast.info("Signed out."), rx.redirect("/login")]

    @rx.event
    def redirect_if_logged_in(self):
        """on_load guard for the login page itself."""
        self.error = ""
        if self.is_logged_in:
            return rx.redirect(self.home_route)
