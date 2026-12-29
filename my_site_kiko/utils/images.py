"""Where the smaller images that scripts/build_site.py makes live.

They are rebuilt from the originals on every build and not kept in git.
"""

import re
from pathlib import Path

from ..config import SITE
from .posts import Post

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
GENERATED_DIR = "/images/generated"
DEFAULT_COVER = "/images/example-cover.jpg"
PROFILE_PHOTO = f"{GENERATED_DIR}/profile.jpg"
# 1200x630 JPG for link previews of every page that isn't a post.
PROFILE_PREVIEW = f"{GENERATED_DIR}/profile-preview.jpg"

# Twice the widest size each kind of image is shown at, for sharp screens.
JOURNEY_WIDTH = 840
POST_WIDTH = 1440

_IMAGE = re.compile(r'(!\[[^\]]*\]\(|<img\b[^>]*?\ssrc=")(/images/[^)"\s]+)')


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
    return _if_made(compressed_cover(post), post.cover or DEFAULT_COVER)


def profile_photo() -> str:
    return _if_made(PROFILE_PHOTO, SITE["profile_image"])


def web_image(path: str, width: int) -> str:
    """Compressed version of an image, at most this wide."""
    return f"{GENERATED_DIR}/web/{width}/{path.rsplit('/', 1)[-1]}.webp"


def display_image(path: str, width: int) -> str:
    return _if_made(web_image(path, width), path)


def images_in(markdown: str) -> list[str]:
    """The site's own images in a post, in order."""
    return [match[2] for match in _IMAGE.finditer(markdown)]


def with_web_images(markdown: str) -> str:
    """A post with its images replaced by the compressed ones."""
    return _IMAGE.sub(lambda match: match[1] + display_image(match[2], POST_WIDTH), markdown)


def _if_made(generated: str, original: str) -> str:
    made, source = asset_file(generated), asset_file(original)
    if made.exists() and made.stat().st_mtime >= source.stat().st_mtime:
        return generated
    return original
