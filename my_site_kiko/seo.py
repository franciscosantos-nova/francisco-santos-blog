"""Per-page <head> metadata: title, description, canonical, Open Graph, Twitter.

Every page goes through page_meta(), so nothing falls back to Reflex's
default og:image (favicon.ico).
"""

from urllib.parse import quote

import reflex as rx

from .config import SITE
from .utils.images import PROFILE_PREVIEW


def absolute_url(path: str) -> str:
    if path.startswith(("http://", "https://")):
        return path
    return f"{SITE['url']}/{quote(path.lstrip('/'))}"


def page_meta(
    route: str,
    title: str,
    description: str,
    image: str = PROFILE_PREVIEW,
    og_type: str = "website",
    og_title: str | None = None,
) -> dict:
    """Keyword arguments for app.add_page()."""
    url = absolute_url(route)
    return {
        "route": route,
        "title": title,
        "description": description,
        "image": absolute_url(image),
        "meta": [
            {"property": "og:title", "content": og_title or title},
            {"property": "og:description", "content": description},
            {"property": "og:type", "content": og_type},
            {"property": "og:url", "content": url},
            {"name": "twitter:card", "content": "summary_large_image"},
            rx.el.link(rel="canonical", href=url),
        ],
    }
