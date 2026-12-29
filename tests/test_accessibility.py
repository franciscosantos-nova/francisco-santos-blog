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
