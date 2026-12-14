"""Login screen — responsive editorial two-column authentication page."""

from __future__ import annotations

import reflex as rx

from ..components.logo import ebai_logo
from ..state.auth import AuthState


def _login_topbar() -> rx.Component:
    """Clean top header with Back link, centered Ebai logo, and theme toggle."""
    return rx.hstack(
        rx.link(
            rx.hstack(
                rx.icon("arrow-left", size=16),
                rx.text(
                    "Back to Home",
                    size="2",
                    weight="medium",
                    display=["none", "inline"],
                ),
                align="center",
                spacing="2",
                color=rx.color_mode_cond(light="#5B789E", dark="var(--gray-11)"),
                _hover={"color": "var(--accent-10)"},
                transition="color 150ms ease",
            ),
            href="/",
            underline="none",
            aria_label="Back to Home",
        ),
        rx.spacer(),
        rx.link(ebai_logo(height="28px"), href="/", underline="none"),
        rx.spacer(),
        rx.color_mode.button(variant="ghost", size="2"),
        width="100%",
        max_width="1240px",
        margin="0 auto",
        padding_x=["1rem", "2rem", "3rem"],
        height=["64px", "76px"],
        align="center",
    )


def _illustration_panel() -> rx.Component:
    """Left editorial illustration panel matching the landing hero art style."""
    return rx.center(
        rx.box(
            rx.image(
                src="/ebai-login-illustration.png",
                alt="Ebai Role-Protected Inventory Access",
                width="100%",
                max_width="430px",
                height="auto",
                display="block",
            ),
            padding=rx.color_mode_cond(light="0", dark="1.25rem"),
            border_radius="24px",
            background=rx.color_mode_cond(
                light="transparent",
                dark="rgba(235, 245, 255, 0.06)",
            ),
            border=rx.color_mode_cond(
                light="none",
                dark="1px solid rgba(147, 197, 253, 0.14)",
            ),
        ),
        width="100%",
        display=["none", "none", "flex"],
    )


def _login_form_card() -> rx.Component:
    """Spacious, uncontrolled Sign-In card (zero WebSocket round-trips while typing)."""
    return rx.card(
        rx.form(
            rx.vstack(
                rx.heading(
                    "Sign in to Ebai",
                    size=rx.breakpoints(initial="6", sm="7"),
                    color=rx.color_mode_cond(light="#0E274D", dark="#F8FAFC"),
                ),
                rx.vstack(
                    rx.text("Username", size="2", weight="medium"),
                    rx.input(
                        rx.input.slot(rx.icon("user", size=16, color="var(--gray-9)")),
                        placeholder="Enter username",
                        name="username",
                        required=True,
                        auto_complete="username",
                        width="100%",
                        size="3",
                    ),
                    spacing="1",
                    align="start",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Password", size="2", weight="medium"),
                    rx.input(
                        rx.input.slot(rx.icon("lock", size=16, color="var(--gray-9)")),
                        placeholder="Enter password",
                        name="password",
                        type="password",
                        required=True,
                        auto_complete="current-password",
                        width="100%",
                        size="3",
                    ),
                    spacing="1",
                    align="start",
                    width="100%",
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
                    "SIGN IN",
                    rx.icon("arrow-right", size=16),
                    type="submit",
                    width="100%",
                    size="3",
                    letter_spacing="0.06em",
                    cursor="pointer",
                    margin_top="0.25rem",
                    box_shadow="0 8px 20px rgba(0, 144, 255, 0.22)",
                ),
                spacing="4",
                align="start",
                width="100%",
            ),
            on_submit=AuthState.submit_login,
            reset_on_submit=False,
            width="100%",
        ),
        width="100%",
        max_width="440px",
        padding=["1.5rem", "2.25rem"],
        border_radius="16px",
        box_shadow=rx.color_mode_cond(
            light="0 18px 46px rgba(14, 39, 77, 0.06)",
            dark="0 18px 46px rgba(0, 0, 0, 0.35)",
        ),
    )


def login_page() -> rx.Component:
    """Dual login form for Admin and User accounts at '/login'."""
    return rx.vstack(
        _login_topbar(),
        rx.center(
            rx.grid(
                _illustration_panel(),
                rx.center(_login_form_card(), width="100%"),
                columns=rx.breakpoints(initial="1", md="2"),
                spacing=rx.breakpoints(initial="6", md="9"),
                align="center",
                width="100%",
                max_width="1120px",
                padding_x=["1rem", "2rem", "3rem"],
                padding_bottom="2.5rem",
            ),
            width="100%",
            flex="1",
        ),
        width="100%",
        min_height="100vh",
        spacing="0",
        background=rx.color_mode_cond(light="#FFFFFF", dark="var(--color-background)"),
    )
