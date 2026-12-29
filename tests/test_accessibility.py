"""What screen readers and people with low vision need from every page."""

import re

import pytest
import reflex as rx

from my_site_kiko.components.scorecard_cards import SCORE_BAD, SCORE_GOOD, SCORE_OK
from my_site_kiko.data.rwa_scorecard import ALL_TOKENS
from my_site_kiko.pages.index import index
from my_site_kiko.pages.journey import journey
from my_site_kiko.pages.not_found import not_found
from my_site_kiko.pages.party import party
from my_site_kiko.pages.post_detail import post_page
from my_site_kiko.pages.posts import posts
from my_site_kiko.pages.projects import projects
from my_site_kiko.pages.rwa_scorecard import rwa_scorecard
from my_site_kiko.pages.rwa_scorecard_how_we_assess import rwa_scorecard_how_we_assess
from my_site_kiko.pages.rwa_scorecard_token import rwa_scorecard_token_page
from my_site_kiko.theme import Color
from my_site_kiko.utils.posts import get_all_posts

PAGES = {
    "home": index,
    "journey": journey,
    "posts": posts,
    "post": post_page(get_all_posts()[0]),
    "projects": projects,
    "party": party,
    "scorecard": rwa_scorecard,
    "how we assess": rwa_scorecard_how_we_assess,
    "token": rwa_scorecard_token_page(ALL_TOKENS[0]),
    "not found": not_found,
}
IMAGE = type(rx.image())
every_page = pytest.mark.parametrize("page", PAGES.values(), ids=PAGES.keys())


def parts(component):
    yield component
    for child in component.children:
        yield from parts(child)


@every_page
def test_every_image_has_alternative_text(page):
    assert [str(p.src) for p in parts(page()) if isinstance(p, IMAGE) and p.alt is None] == []


def luminance(color):
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@pytest.mark.parametrize(
    "color", [Color.text, Color.text_muted, Color.text_faint, SCORE_GOOD, SCORE_OK, SCORE_BAD]
)
def test_text_can_be_read_against_the_background(color):
    low, high = sorted((luminance(color), luminance(Color.bg)))
    assert (high + 0.05) / (low + 0.05) >= 4.5


HEADING = type(rx.heading(""))
HTML = type(rx.html("<p></p>"))


def heading_levels(page):
    levels = []
    for part in parts(page()):
        if isinstance(part, HEADING):
            levels.append(int(str(part.as_).strip('"')[1]) if part.as_ is not None else 1)
        elif isinstance(part, HTML):
            levels += [int(level) for level in re.findall(r"<h([1-6])\b", str(part))]
    return levels


@every_page
def test_headings_start_at_one_and_skip_no_level(page):
    levels = heading_levels(page)
    assert levels[0] == 1 and levels.count(1) == 1, levels
    assert all(after <= before + 1 for before, after in zip(levels, levels[1:])), levels


@every_page
def test_every_page_has_one_main_landmark(page):
    assert [p.tag for p in parts(page())].count("main") == 1
