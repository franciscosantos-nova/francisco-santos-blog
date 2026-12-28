import reflex as rx

from my_site_kiko.config import SITE

config = rx.Config(
    app_name="my_site_kiko",
    # Used for the absolute URLs in sitemap.xml.
    deploy_url=SITE["url"],
    # Cloudflare compresses responses itself.
    frontend_compression_formats=[],
    plugins=[rx.plugins.SitemapPlugin()],
)
