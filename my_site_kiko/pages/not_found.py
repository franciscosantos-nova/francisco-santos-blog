"""404 page. scripts/build_site.py turns NOT_FOUND_ROUTE into 404.html."""

import reflex as rx

from ..components.layout import page_shell
from ..theme import Color, Spacing

NOT_FOUND_ROUTE = "/not-found"


def not_found() -> rx.Component:
    return page_shell(
        rx.box(
            rx.heading("Page not found", as_="h1", size="7"),
            rx.text(
                "There is nothing at this address.",
                color=Color.text_muted,
                margin_top="0.5rem",
                margin_bottom="1rem",
            ),
            rx.link("← Back to home", href="/", color=Color.accent),
            width="100%",
            max_width=Spacing.content_max_width,
            margin="0 auto",
            padding_bottom=Spacing.section_gap,
        )
    )
