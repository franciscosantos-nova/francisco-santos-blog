"""Phoenix page: who kept using stablecoins, and how my bets are doing.

Built from data/party/ at build time, with no State. The daily workflow updates
the data and rebuilds the site.
"""

from datetime import datetime, timezone

import reflex as rx

from ..components.layout import page_shell
from ..components.party_charts import charts_html
from ..components.party_sections import (
    bets_html,
    charts_intro_html,
    charts_note_html,
    comparison_html,
    confidence_html,
    long_bets_html,
    style,
)
from ..data.party import load_daily, load_json
from ..theme import BORDER, Color, Spacing, bp

GAP = "clamp(2.5rem, 6vw, 4rem)"


def _section(*html: str, line: bool = True) -> rx.Component:
    return rx.box(
        *[rx.html(part) for part in html],
        border_top=BORDER if line else None,
        padding_top=GAP if line else "2rem",
        padding_bottom=GAP,
        width="100%",
    )


def party() -> rx.Component:
    daily = load_daily()
    manual = load_json("manual.json")
    bets = load_json("bets.json")
    today = datetime.now(timezone.utc).date()

    return page_shell(
        rx.link(
            "← Back to Projects",
            href="/projects",
            color=Color.accent,
            font_weight="600",
            margin_bottom="1.5rem",
            display="inline-block",
        ),
        rx.heading(
            "Phoenix",
            as_="h1",
            size=bp("6", "7", "8"),
            weight="bold",
            margin_bottom="0.75rem",
        ),
        rx.text(
            "Phoenix is a Stablecoin Adoption Tracker based on my bets. Crypto "
            "prices fell in 2026, so it follows who kept using stablecoins "
            "anyway, and checks every day whether my predictions hold up.",
            size=bp("3", "3", "4"),
            color=Color.text_muted,
            max_width=Spacing.content_max_width,
        ),
        _section(style() + comparison_html(manual), line=False),
        _section(
            charts_intro_html(daily, today),
            f'<div style="margin-top:22px">{charts_html(daily)}</div>',
            charts_note_html(daily),
        ),
        _section(bets_html(bets, daily, manual, today)),
        _section(long_bets_html(manual), line=False),
        _section(confidence_html(manual, daily), line=False),
        rx.text(
            "Independent student project. Not investment advice.",
            size="1",
            color=Color.text_faint,
        ),
    )
