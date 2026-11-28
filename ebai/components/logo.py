"""Reusable Ebai brand logo component with automatic light/dark mode switching."""

from __future__ import annotations

import reflex as rx


def ebai_logo(
    height: str = "32px",
    show_wordmark: bool = True,
) -> rx.Component:
    """Render the Ebai logo (full horizontal lockup or square badge mark)."""
    if not show_wordmark:
        return rx.image(
            src="/ebai-mark.svg",
            alt="Ebai",
            height=height,
            width=height,
            flex_shrink="0",
        )

    return rx.color_mode_cond(
        light=rx.image(
            src="/ebai-logo-light.svg",
            alt="Ebai",
            height=height,
            width="auto",
            flex_shrink="0",
        ),
        dark=rx.image(
            src="/ebai-logo-dark.svg",
            alt="Ebai",
            height=height,
            width="auto",
            flex_shrink="0",
        ),
    )
