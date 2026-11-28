"""Login screen — the public entry point."""

from __future__ import annotations

import reflex as rx

from ..components.logo import ebai_logo
from ..state.auth import AuthState


def login_page() -> rx.Component:
    """Dual login form for Admin and User accounts."""
    return rx.center(
        rx.card(
            rx.vstack(
                ebai_logo(height="44px"),
                rx.text(
                    "Inventory system",
                    color_scheme="gray",
                    size="3",
                ),
                rx.divider(),
                rx.input(
                    placeholder="Username",
                    value=AuthState.form_username,
                    on_change=AuthState.set_form_username,
                    width="100%",
                    size="3",
                ),
                rx.input(
                    placeholder="Password",
                    type="password",
                    value=AuthState.form_password,
                    on_change=AuthState.set_form_password,
                    width="100%",
                    size="3",
                ),
                rx.cond(
                    AuthState.error != "",
                    rx.callout(
                        AuthState.error,
                        icon="triangle_alert",
                        color_scheme="red",
                        size="1",
                        width="100%",
                    ),
                ),
                rx.button(
                    "Sign in",
                    on_click=AuthState.login,
                    width="100%",
                    size="3",
                ),
                rx.divider(),
                rx.text(
                    "",
                    size="1",
                    color_scheme="gray",
                ),
                spacing="3",
                align="center",
                width="100%",
            ),
            width="100%",
            max_width="380px",
            padding="1.5rem",
        ),
        rx.color_mode.button(position="top-right"),
        width="100%",
        min_height="100vh",
    )
