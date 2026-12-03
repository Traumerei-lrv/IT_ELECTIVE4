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
    """Holds the active session and guards protected routes."""

    username: str = ""
    role: str = ""
    error: str = ""

    # Login form fields.
    form_username: str = ""
    form_password: str = ""

    @rx.var
    def is_logged_in(self) -> bool:
        """Whether a session is active."""
        return self.username != ""

    @rx.var
    def is_admin(self) -> bool:
        """Whether the active session is an Admin."""
        return self.role == ROLE_ADMIN

    @rx.var
    def is_user(self) -> bool:
        """Whether the active session is a regular User."""
        return self.role == ROLE_USER

    @rx.var
    def current_path(self) -> str:
        """The route currently shown, used to highlight the active menu item."""
        return self.router.url.path

    @rx.var
    def home_route(self) -> str:
        """Where the active role belongs."""
        if self.is_admin:
            return "/admin"
        if self.is_user:
            return "/store"
        return "/"

    @rx.event
    def set_form_username(self, value: str):
        """Track the username input."""
        self.form_username = value
        self.error = ""

    @rx.event
    def set_form_password(self, value: str):
        """Track the password input."""
        self.form_password = value
        self.error = ""

    @rx.event
    def login(self):
        """Validate credentials and route the account to its dashboard."""
        account = ACCOUNTS.get(self.form_username.strip().lower())
        if account is None or account.password != self.form_password:
            self.error = "Invalid username or password."
            return rx.toast.error(self.error)

        self.username = account.username
        self.role = account.role
        self.error = ""
        self.form_username = ""
        self.form_password = ""
        return [
            rx.toast.success(f"Welcome back, {self.username}!"),
            rx.redirect(self.home_route),
        ]

    @rx.event
    def submit_login(self, _form_data: dict[str, object]):
        """Handle Enter-key or button form submission on the login page."""
        return self.login()

    @rx.event
    def logout(self):
        """Clear the session and return to the login screen."""
        self.username = ""
        self.role = ""
        self.error = ""
        self.form_username = ""
        self.form_password = ""
        return [rx.toast.info("Signed out."), rx.redirect("/login")]

    @rx.event
    def require_login(self):
        """on_load guard: send anonymous visitors to the login screen."""
        if not self.is_logged_in:
            return rx.redirect("/login")

    @rx.event
    def require_admin(self):
        """on_load guard for Admin-only routes."""
        if not self.is_logged_in:
            return rx.redirect("/login")
        if not self.is_admin:
            return [
                rx.toast.error("Admins only."),
                rx.redirect("/store"),
            ]

    @rx.event
    def require_user(self):
        """on_load guard for the storefront."""
        if not self.is_logged_in:
            return rx.redirect("/login")
        if not self.is_user:
            return rx.redirect("/admin")

    @rx.event
    def redirect_if_logged_in(self):
        """on_load guard for the login page itself."""
        if self.is_logged_in:
            return rx.redirect(self.home_route)
