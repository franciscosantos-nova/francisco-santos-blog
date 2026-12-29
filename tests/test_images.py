import os

import pytest
from PIL import Image

from my_site_kiko.config import SITE
from my_site_kiko.seo import absolute_url, page_meta
from my_site_kiko.utils import images
from scripts import build_site


@pytest.fixture
def assets(tmp_path, monkeypatch):
    """An assets folder with a heavy photo in place of every image used here."""
    monkeypatch.setattr(images, "ASSETS_DIR", tmp_path)
    noise = Image.frombytes("RGB", (1000, 920), os.urandom(1000 * 920 * 3))
    for path in (SITE["profile_image"], "/images/heavy.png"):
        file = images.asset_file(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        noise.resize((2000, 1840)).save(file)
    Image.new("RGB", (50, 50)).save(images.asset_file("/images/light.png"))
    return tmp_path


def test_the_profile_photo_is_made_small_for_the_site_and_previews(assets):
    build_site.make_profile_images()
    with Image.open(images.asset_file(images.PROFILE_PREVIEW)) as preview:
        assert (preview.format, preview.size) == ("JPEG", (1200, 630))
    with Image.open(images.asset_file(images.profile_photo())) as photo:
        assert min(photo.size) == 520  # twice the 260px it is shown at


def test_pages_use_the_preview_and_not_the_original():
    assert page_meta("/", "t", "d")["image"] == absolute_url(images.PROFILE_PREVIEW)


def test_heavy_images_are_compressed_and_light_ones_are_not(assets):
    assert images.display_image("/images/heavy.png", 840) == "/images/heavy.png"
    build_site.make_web_images([("/images/heavy.png", 840), ("/images/light.png", 840)])
    small = images.display_image("/images/heavy.png", 840)
    with Image.open(images.asset_file(small)) as image:
        assert image.width == 840
    assert images.asset_file("/images/heavy.png").exists()
    assert images.display_image("/images/light.png", 840) == "/images/light.png"


def test_posts_point_to_the_compressed_images(assets):
    build_site.make_web_images([("/images/heavy.png", images.POST_WIDTH)])
    small = images.display_image("/images/heavy.png", images.POST_WIDTH)
    text = 'A /images/heavy.png ![chart (1)](/images/heavy.png)\n<img alt="x" src="/images/heavy.png" />'
    assert images.with_web_images(text) == f'A /images/heavy.png ![chart (1)]({small})\n<img alt="x" src="{small}" />'
    assert images.images_in(text) == ["/images/heavy.png"] * 2
