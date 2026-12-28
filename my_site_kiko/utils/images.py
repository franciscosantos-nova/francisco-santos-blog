"""Where the images that scripts/build_site.py makes from each post cover live.

They are rebuilt from the originals on every build and not kept in git.
"""

from pathlib import Path

from .posts import Post

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
GENERATED_DIR = "/images/generated"
DEFAULT_COVER = "/images/example-cover.jpg"


def asset_file(path: str) -> Path:
    return ASSETS_DIR / path.lstrip("/")


def og_image(post: Post) -> str:
    """1200x630 JPG for link previews."""
    return f"{GENERATED_DIR}/og/{post.slug}.jpg"


def compressed_cover(post: Post) -> str:
    return f"{GENERATED_DIR}/covers/{post.slug}.jpg"


def display_cover(post: Post) -> str:
    """Cover to show on the site: the compressed one if the build made it.

    Falls back to the original, so `reflex run` works without a build.
    """
    original = post.cover or DEFAULT_COVER
    compressed = asset_file(compressed_cover(post))
    if (
        compressed.exists()
        and compressed.stat().st_mtime >= asset_file(original).stat().st_mtime
    ):
        return compressed_cover(post)
    return original
