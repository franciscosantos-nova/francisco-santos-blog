"""App entry point: creates the Reflex App and registers every route."""

import reflex as rx

from .config import SITE
from .data.projects import PROJECTS
from .data.rwa_scorecard import ALL_TOKENS
from .pages.index import index
from .pages.journey import journey
from .pages.not_found import NOT_FOUND_ROUTE, not_found
from .pages.party import party
from .pages.post_detail import post_not_found_page, post_page
from .pages.posts import posts
from .pages.projects import projects
from .pages.rwa_scorecard import rwa_scorecard
from .pages.rwa_scorecard_how_we_assess import rwa_scorecard_how_we_assess
from .pages.rwa_scorecard_token import (
    rwa_scorecard_token_not_found_page,
    rwa_scorecard_token_page,
)
from .seo import absolute_url, page_meta
from .theme import Color, FONT_FAMILY, GOOGLE_FONT_STYLESHEET
from .utils.images import PROFILE_PREVIEW, og_image
from .utils.posts import get_all_posts

app = rx.App(
    # No State anywhere, so don't open a websocket: a static site has no backend,
    # and the browser would retry forever, logging an error each time.
    enable_state=False,
    theme=rx.theme(
        appearance="light",
        accent_color="blue",
        gray_color="slate",
        radius="large",
        scaling="100%",
    ),
    style={
        "font_family": FONT_FAMILY,
        "background_color": Color.bg,
        "color": Color.text,
    },
    stylesheets=[GOOGLE_FONT_STYLESHEET, "post-content.css"],
)
# This site has no State anywhere, so it never needs a live backend
# connection -- but Reflex's default "Overlay" app-wrap still renders a
# connection-error banner/pulser whenever it can't open the websocket,
# which is always true for a static export served with no backend at all.
# There's no `overlay_component` App field in this Reflex version (0.9.12);
# the equivalent is overriding the "Overlay" entry in app_wraps directly.
app.app_wraps[5, "Overlay"] = lambda stateful: None

app.add_page(
    index,
    **page_meta(
        "/",
        title=f"{SITE['name']} — {SITE['role']}",
        description=SITE["tagline"],
    ),
)
app.add_page(
    journey,
    **page_meta(
        "/journey",
        title=f"Journey — {SITE['name']}",
        description=(
            "Milestones on the way to becoming an expert in RWA tokenization "
            "and on-chain finance."
        ),
    ),
)
app.add_page(
    posts,
    **page_meta(
        "/posts",
        title=f"Posts — {SITE['name']}",
        description=(
            "Writing on RWA tokenization, on-chain finance and what I'm "
            "learning along the way."
        ),
    ),
)
for _post in get_all_posts():
    app.add_page(
        post_page(_post),
        **page_meta(
            f"/posts/{_post.slug}",
            title=f"{_post.title} — {SITE['name']}",
            description=_post.excerpt,
            image=og_image(_post),
            og_type="article",
            og_title=_post.title,
        ),
    )
app.add_page(
    post_not_found_page, route="/posts/[slug]", title=f"Post — {SITE['name']}"
)
app.add_page(
    projects,
    **page_meta(
        "/projects",
        title=f"Projects — {SITE['name']}",
        description=f"Projects by {SITE['name']}: "
        + " and ".join(p["title"] for p in PROJECTS)
        + ".",
    ),
)
app.add_page(
    party,
    **page_meta(
        "/projects/still-at-the-party",
        title=f"Phoenix — {SITE['name']}",
        description=(
            "A Stablecoin Adoption Tracker based on my five bets for 2027: who "
            "keeps using stablecoins, and whether I was right. Updated daily."
        ),
    ),
)
app.add_page(
    rwa_scorecard,
    **page_meta(
        "/projects/rwa-scorecard",
        title=f"RWA Oracle Scorecard — {SITE['name']}",
        description=(
            "How verifiable is the on-chain data behind tokenized real-world "
            "assets? Ranked by how transparent and verifiable each asset's "
            "data is."
        ),
    ),
)
app.add_page(
    rwa_scorecard_how_we_assess,
    **page_meta(
        "/projects/rwa-scorecard/how-we-assess",
        title=f"How We Assess — RWA Oracle Scorecard — {SITE['name']}",
        description=(
            "The methodology behind the RWA Oracle Scorecard: freshness, "
            "supply vs. reserves, price vs. NAV, and who controls it."
        ),
    ),
)
for _entry in ALL_TOKENS:
    app.add_page(
        rwa_scorecard_token_page(_entry),
        **page_meta(
            f"/projects/rwa-scorecard/{_entry['slug']}",
            title=f"{_entry['symbol']} — RWA Oracle Scorecard — {SITE['name']}",
            description=(
                f"How verifiable is the on-chain data behind {_entry['name']} "
                f"({_entry['symbol']}), issued by {_entry['issuer']}?"
            ),
        ),
    )
app.add_page(
    rwa_scorecard_token_not_found_page,
    route="/projects/rwa-scorecard/[slug]",
    title=f"Asset — RWA Oracle Scorecard — {SITE['name']}",
)

# "404" handles unknown links clicked inside the app. NOT_FOUND_ROUTE is the
# same page at a normal route, so that it gets prerendered; build_site.py moves
# it to 404.html, which Cloudflare Pages serves with a real 404 status.
for _route in ("404", NOT_FOUND_ROUTE):
    app.add_page(
        not_found,
        route=_route,
        title=f"Page not found — {SITE['name']}",
        description="There is nothing at this address.",
        image=absolute_url(PROFILE_PREVIEW),
        meta=[{"name": "robots", "content": "noindex"}],
        context={"sitemap": None},
    )
