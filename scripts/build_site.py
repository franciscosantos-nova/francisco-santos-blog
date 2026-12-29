"""Builds the static site into .web/build/client, ready for Cloudflare Pages.

    python scripts/build_site.py

1. Makes the preview images, and smaller versions of the heavy ones: covers, the
   profile photo, and the images in posts and on the Journey page.
2. Runs `reflex export` with prerendering, one HTML file per route.
3. Turns the prerendered not-found page into 404.html.
4. Removes images that no page uses.
5. Checks every page's text, metadata and images. If any is wrong it exits with an
   error and moves the output to .web/build/failed, so it can't be deployed.
"""

import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, unquote
from xml.etree import ElementTree

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from my_site_kiko.config import SITE  # noqa: E402
from my_site_kiko.data.journey import MILESTONES  # noqa: E402
from my_site_kiko.pages.not_found import NOT_FOUND_ROUTE  # noqa: E402
from my_site_kiko.seo import absolute_url  # noqa: E402
from my_site_kiko.utils.images import (  # noqa: E402
    DEFAULT_COVER,
    GENERATED_DIR,
    JOURNEY_WIDTH,
    POST_WIDTH,
    PROFILE_PHOTO,
    PROFILE_PREVIEW,
    asset_file,
    compressed_cover,
    images_in,
    og_image,
    web_image,
)
from my_site_kiko.utils.posts import Post, get_all_posts  # noqa: E402

BUILD_DIR = ROOT / ".web" / "build" / "client"
FAILED_DIR = BUILD_DIR.with_name("failed")

OG_SIZE = (1200, 630)
OG_MAX_BYTES = 300_000
# Images heavier than this are compressed for the site. Covers, to this width at most.
MAX_BYTES = 300_000
COVER_WIDTH = 1600
IMAGE_SUFFIXES = {".avif", ".gif", ".ico", ".jpeg", ".jpg", ".png", ".svg", ".webp"}

# Twice the 260px the profile photo is shown at.
PROFILE_SIZE = 520
# Keeps the whole face, with room above it, in the wide preview.
PROFILE_CENTER = (0.5, 0.4)

# The navbar, footer and Reflex badge alone are about 15 words.
MIN_WORDS = 40
# Share of a post's Markdown words that must be in its HTML.
MIN_POST_COVERAGE = 0.9

REQUIRED_META = (
    "description",
    "og:title",
    "og:description",
    "og:type",
    "og:url",
    "og:image",
    "twitter:card",
)


class Page(HTMLParser):
    """Title, metadata and visible text of an HTML file, without running JS."""

    def __init__(self, html: str):
        super().__init__()
        self.titles: list[str] = []
        self.meta: dict[str, list[str]] = {}
        self.canonicals: list[str] = []
        self.images: list[str] = []
        self.text: list[str] = []
        self._inside: str | None = None
        self._in_svg = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and (key := attrs.get("property") or attrs.get("name")):
            self.meta.setdefault(key, []).append(attrs.get("content") or "")
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href") or "")
        elif tag == "img":
            self.images.append(attrs.get("src") or "")
        elif tag == "svg":
            self._in_svg = True
        elif tag in ("script", "style") or (tag == "title" and not self._in_svg):
            self._inside = tag
            if tag == "title":
                self.titles.append("")

    def handle_endtag(self, tag):
        if tag == "svg":
            self._in_svg = False
        elif tag == self._inside:
            self._inside = None

    def handle_data(self, data):
        if self._inside is None:
            self.text.append(data)
        elif self._inside == "title":
            self.titles[-1] += data

    @property
    def words(self) -> list[str]:
        return re.findall(r"\w+", " ".join(self.text))


def render_svg(path: Path) -> Image.Image:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": OG_SIZE[0], "height": OG_SIZE[1]})
        page.goto(path.as_uri())
        png = page.screenshot()
        browser.close()
    return Image.open(BytesIO(png))


def open_flat(path: Path) -> Image.Image:
    """Open an image upright, as RGB on a white background."""
    image = render_svg(path) if path.suffix.lower() == ".svg" else Image.open(path)
    image = ImageOps.exif_transpose(image).convert("RGBA")
    background = Image.new("RGBA", image.size, "white")
    return Image.alpha_composite(background, image).convert("RGB")


def save_jpeg(image: Image.Image, path: str, max_bytes: int | None = None) -> None:
    target = asset_file(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    for quality in range(85, 30, -5):
        image.save(target, "JPEG", quality=quality, optimize=True, progressive=True)
        if max_bytes is None or target.stat().st_size < max_bytes:
            return


def make_post_images() -> None:
    shutil.rmtree(asset_file(GENERATED_DIR), ignore_errors=True)
    for post in get_all_posts():
        source = asset_file(post.cover or DEFAULT_COVER)
        if not source.is_file():
            sys.exit(f"error: cover of post '{post.slug}' not found: {source}")
        image = open_flat(source)
        save_jpeg(ImageOps.fit(image, OG_SIZE), og_image(post), OG_MAX_BYTES)

        is_svg = source.suffix.lower() == ".svg"
        is_large = source.stat().st_size > MAX_BYTES
        if is_large and not is_svg:
            if image.width > COVER_WIDTH:
                height = round(image.height * COVER_WIDTH / image.width)
                image = image.resize((COVER_WIDTH, height))
            save_jpeg(image, compressed_cover(post))


def make_profile_images() -> None:
    image = open_flat(asset_file(SITE["profile_image"]))
    preview = ImageOps.fit(image, OG_SIZE, centering=PROFILE_CENTER)
    save_jpeg(preview, PROFILE_PREVIEW, OG_MAX_BYTES)
    scale = PROFILE_SIZE / min(image.size)
    save_jpeg(image.resize([round(side * scale) for side in image.size]), PROFILE_PHOTO)


def content_images() -> list[tuple[str, int]]:
    """Images on the Journey page and in posts, and the width each needs."""
    journey = [(m["image"], JOURNEY_WIDTH) for m in MILESTONES if m["image"]]
    return journey + [(p, POST_WIDTH) for post in get_all_posts() for p in images_in(post.content)]


def make_web_images(wanted: list[tuple[str, int]]) -> None:
    for path, width in dict.fromkeys(wanted):
        source = asset_file(path)
        # verify() reports an image that doesn't exist.
        if not source.is_file() or source.stat().st_size <= MAX_BYTES:
            continue
        if source.suffix.lower() in (".svg", ".gif"):
            continue
        image = open_flat(source)
        if image.width > width:
            image = image.resize((width, round(image.height * width / image.width)))
        target = asset_file(web_image(path, width))
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, "WEBP", quality=85, method=6)


def export() -> None:
    # REFLEX_SSR overrides the --ssr flag, so set both.
    subprocess.run(
        [sys.executable, "-m", "reflex", "export"]
        + ["--frontend-only", "--no-zip", "--ssr", "--env", "prod"],
        cwd=ROOT,
        env={**os.environ, "REFLEX_SSR": "true"},
        check=True,
    )


def write_404() -> None:
    """Replace Reflex's empty 404.html with the prerendered not-found page.

    It is served at whatever URL was requested, which doesn't match the route
    it was rendered for, so its scripts are removed instead of hydrating it.
    The page only has plain links and works without them.
    """
    name = NOT_FOUND_ROUTE.strip("/")
    html = (BUILD_DIR / f"{name}.html").read_text(encoding="utf-8")
    head, body = html.split("</head>", 1)
    head = re.sub(r'<link rel="modulepreload"[^>]*>', "", head)
    body = re.sub(r"<script\b.*?</script>", "", body, flags=re.DOTALL)
    (BUILD_DIR / "404.html").write_text(f"{head}</head>{body}", encoding="utf-8")

    (BUILD_DIR / f"{name}.html").unlink()
    shutil.rmtree(BUILD_DIR / name)
    # The empty app shell; nothing should be able to land on it.
    (BUILD_DIR / "__spa-fallback.html").unlink(missing_ok=True)


def remove_unused_images() -> None:
    """Delete images that no page, script or stylesheet mentions."""
    text = "".join(
        file.read_text(encoding="utf-8")
        for file in BUILD_DIR.rglob("*")
        if file.suffix in {".html", ".js", ".css"}
    )
    removed = 0
    for file in list(BUILD_DIR.rglob("*")):
        path = "/" + file.relative_to(BUILD_DIR).as_posix()
        if file.suffix.lower() not in IMAGE_SUFFIXES or path == "/favicon.ico":
            continue
        if path not in text and quote(path) not in text:
            removed += file.stat().st_size
            file.unlink()
    print(f"left out {removed / 1e6:.1f} MB of unused images")


def sitemap_urls() -> list[str]:
    root = ElementTree.parse(BUILD_DIR / "sitemap.xml").getroot()
    return [el.text or "" for el in root.findall(".//{*}loc")]


def html_file(url: str) -> Path:
    path = url.removeprefix(SITE["url"]).strip("/")
    return BUILD_DIR / (f"{path}.html" if path else "index.html")


def markdown_words(markdown: str) -> Counter:
    text = re.sub(r"<style.*?</style>|<!--.*?-->|<[^>]+>", " ", markdown, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|\]\([^)]*\)", " ", text)
    return Counter(re.findall(r"\w+", text))


def check_page(url: str, page: Page) -> list[str]:
    problems = []
    if len(page.words) < MIN_WORDS:
        problems.append(f"only {len(page.words)} words of text")
    if len(page.titles) != 1 or not page.titles[0].strip():
        problems.append(f"should have one title, got {page.titles}")
    for key in REQUIRED_META:
        values = page.meta.get(key, [])
        if len(values) != 1 or not values[0].strip():
            problems.append(f"{key} should appear once with a value, got {values}")
    if page.canonicals != [url]:
        problems.append(f"canonical is {page.canonicals}")
    if page.meta.get("og:url") != [url]:
        problems.append(f"og:url is {page.meta.get('og:url')}")

    image = page.meta.get("og:image", [""])[0]
    if not image.lower().endswith((".jpg", ".jpeg", ".png")):
        problems.append(f"og:image is not a JPG or PNG: {image}")
    elif image.startswith(SITE["url"]):
        local = unquote(image.removeprefix(SITE["url"])).lstrip("/")
        if not (BUILD_DIR / local).is_file():
            problems.append(f"og:image does not exist: {image}")
    elif not image.startswith("https://"):
        problems.append(f"og:image is not an absolute URL: {image}")

    for src in page.images:
        if src.startswith("/") and not (BUILD_DIR / unquote(src).lstrip("/")).is_file():
            problems.append(f"image does not exist: {src}")
    return problems


def check_og_image(post: Post, page: Page) -> list[str]:
    if page.meta.get("og:image") != [absolute_url(og_image(post))]:
        return [f"og:image is {page.meta.get('og:image')}"]
    file = BUILD_DIR / og_image(post).lstrip("/")
    if not file.is_file():
        return []  # already reported by check_page
    with Image.open(file) as image:
        found = (image.format, image.size)
    problems = []
    if found != ("JPEG", OG_SIZE):
        problems.append(f"og:image is {found}")
    if file.stat().st_size >= OG_MAX_BYTES:
        problems.append(f"og:image is {file.stat().st_size} bytes")
    return problems


def verify() -> list[str]:
    urls = sitemap_urls()
    posts = {absolute_url(f"/posts/{p.slug}"): p for p in get_all_posts()}
    errors = [f"{url}: missing from the sitemap" for url in posts if url not in urls]

    seen_titles: dict[str, str] = {}
    for url in urls:
        if not url.startswith(SITE["url"]):
            errors.append(f"{url}: sitemap URL is not on {SITE['url']}")
            continue
        file = html_file(url)
        if not file.is_file():
            errors.append(f"{url}: not prerendered, {file} does not exist")
            continue
        page = Page(file.read_text(encoding="utf-8"))
        problems = check_page(url, page)
        for title in page.titles:
            if title in seen_titles:
                problems.append(f"same title as {seen_titles[title]}")
            seen_titles[title] = url
        if post := posts.get(url):
            problems += check_og_image(post, page)
            expected = markdown_words(post.content)
            found = (expected & Counter(page.words)).total()
            if found < MIN_POST_COVERAGE * expected.total():
                problems.append(f"{found} of {expected.total()} post words in the HTML")
        errors += [f"{url}: {problem}" for problem in problems]
        print(f"{len(page.words):>6} words  {url}")

    redirects = (BUILD_DIR / "_redirects").read_text(encoding="utf-8")
    if re.search(r"^/\*\s", redirects, flags=re.MULTILINE):
        errors.append("_redirects has a catch-all rule, so unknown URLs won't be 404")
    return errors


def fail(errors: list[str]) -> int:
    shutil.rmtree(FAILED_DIR, ignore_errors=True)
    try:
        BUILD_DIR.rename(FAILED_DIR)
    except PermissionError:  # On Windows, while a dev server is watching it.
        shutil.rmtree(BUILD_DIR, ignore_errors=True)
    print("\nBUILD FAILED, nothing to deploy:", *errors, sep="\n  ", file=sys.stderr)
    return 1


def main() -> int:
    make_post_images()
    make_profile_images()
    make_web_images(content_images())
    export()
    if not html_file(absolute_url(NOT_FOUND_ROUTE)).is_file():
        return fail(
            [
                "the pages were not prerendered.",
                "If `reflex run` is open in this folder, stop it and build again: "
                "both write to .web, and it turns prerendering off.",
            ]
        )
    write_404()
    remove_unused_images()
    if errors := verify():
        return fail(errors)
    print(f"\nOK, ready to deploy: {BUILD_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
