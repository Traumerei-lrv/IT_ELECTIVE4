"""Public landing page — responsive single-screen editorial hero for Ebai."""

from __future__ import annotations

import reflex as rx

from ..components.logo import ebai_logo
from ..state.auth import AuthState


def _public_header() -> rx.Component:
    """Minimalist top bar with logo, theme toggle, and Sign In action."""
    return rx.hstack(
        rx.link(
            ebai_logo(height="30px"),
            href="/",
            underline="none",
        ),
        rx.spacer(),
        rx.hstack(
            rx.color_mode.button(variant="ghost", size="2"),
            rx.cond(
                AuthState.is_logged_in,
                rx.link(
                    rx.button(
                        "Open Workspace",
                        rx.icon("arrow-right", size=15),
                        size="2",
                        cursor="pointer",
                    ),
                    href=AuthState.home_route,
                    underline="none",
                ),
                rx.link(
                    rx.button(
                        rx.icon("user", size=15),
                        "Sign In",
                        variant="outline",
                        color_scheme="gray",
                        size="2",
                        cursor="pointer",
                    ),
                    href="/login",
                    underline="none",
                ),
            ),
            spacing="2",
            align="center",
        ),
        width="100%",
        max_width="1240px",
        margin="0 auto",
        padding_x=["1rem", "2rem", "3rem"],
        height=["68px", "76px", "80px"],
        align="center",
    )


def _hero_section() -> rx.Component:
    """Airy two-column editorial hero with Ebai inventory illustration."""
    return rx.center(
        rx.grid(
            rx.vstack(
                rx.vstack(
                    rx.heading(
                        "INVENTORY",
                        font_size=["2.1rem", "2.85rem", "3.4rem"],
                        line_height="1.06",
                        letter_spacing="-0.015em",
                        weight="bold",
                        color="var(--accent-9)",
                    ),
                    rx.heading(
                        "MANAGEMENT",
                        font_size=["2.1rem", "2.85rem", "3.4rem"],
                        line_height="1.06",
                        letter_spacing="-0.015em",
                        weight="bold",
                        color=rx.color_mode_cond(light="#0E274D", dark="#F8FAFC"),
                    ),
                    spacing="0",
                    align="start",
                ),
                rx.text(
                    "Organize warehouse stock, monitor Low Stock & Overstock analytics "
                    "in real time, and sync every customer storefront checkout "
                    "automatically across devices.",
                    size=rx.breakpoints(initial="3", sm="4"),
                    line_height="1.7",
                    color="var(--gray-11)",
                    max_width="460px",
                ),
                rx.hstack(
                    rx.cond(
                        AuthState.is_logged_in,
                        rx.link(
                            rx.button(
                                "OPEN WORKSPACE",
                                rx.icon("arrow-right", size=16),
                                size=rx.breakpoints(initial="3", sm="4"),
                                letter_spacing="0.06em",
                                padding_x=["1.5rem", "2rem"],
                                cursor="pointer",
                                box_shadow="0 8px 22px rgba(0, 144, 255, 0.24)",
                            ),
                            href=AuthState.home_route,
                            underline="none",
                        ),
                        rx.link(
                            rx.button(
                                "GET STARTED",
                                rx.icon("arrow-right", size=16),
                                size=rx.breakpoints(initial="3", sm="4"),
                                letter_spacing="0.06em",
                                padding_x=["1.5rem", "2rem"],
                                cursor="pointer",
                                box_shadow="0 8px 22px rgba(0, 144, 255, 0.24)",
                            ),
                            href="/login",
                            underline="none",
                        ),
                    ),
                    padding_top="0.5rem",
                ),
                spacing="4",
                align="start",
                width="100%",
            ),
            rx.center(
                rx.box(
                    rx.image(
                        src="/ebai-hero-illustration.png",
                        alt="Ebai Inventory Management Illustration",
                        width="100%",
                        max_width=["360px", "480px", "600px"],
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
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing=rx.breakpoints(initial="6", lg="8"),
            align="center",
            width="100%",
            max_width="1240px",
            padding_x=["1rem", "2rem", "3rem"],
            padding_y=["1.25rem", "2rem"],
        ),
        width="100%",
        flex="1",
    )


def landing_page() -> rx.Component:
    """Single-screen public landing page at '/'."""
    return rx.vstack(
        _public_header(),
        _hero_section(),
        width="100%",
        spacing="0",
        min_height="100vh",
        background=rx.color_mode_cond(light="#FFFFFF", dark="var(--color-background)"),
    )
