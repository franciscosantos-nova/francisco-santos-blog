"""Small rounded label for a tag, used on post and project cards and posts."""

import reflex as rx

from ..theme import Color


def tag_pill(tag: str) -> rx.Component:
    return rx.box(
        rx.text(tag, size="1", weight="medium", color=Color.accent),
        padding_x="0.6rem",
        padding_y="0.2rem",
        border_radius="999px",
        background=Color.accent_soft,
    )
