"""Projects shown on the /projects page.

Each entry supports:
    title: str
    description: str
    tags: list[str]
    image: str | None     path under assets/, e.g. "/images/foo.jpg"
    image_fit: str        "cover" (default, for photos) or "contain" (for
                           a logo that shouldn't be cropped)
    header: str            "image" (default), or a drawn header with no
                           image file: "coat_check" (RWA Scorecard) or
                           "party" (Phoenix)
    href: str             external URL or internal route
    is_external: bool     True opens in a new tab with rel=noopener
"""

PROJECTS = [
    {
        "title": "Phoenix",
        "description": (
            "A Stablecoin Adoption Tracker based on my bets: who keeps using "
            "stablecoins, and whether my predictions hold up."
        ),
        "tags": ["5 bets", "Updated daily"],
        "image": None,
        "header": "party",
        "href": "/projects/still-at-the-party",
        "is_external": False,
    },
    {
        "title": "NovaExchange",
        "description": (
            "An international mobility platform written in Python, funded by "
            "the Haddad Institute and implemented at Nova SU."
        ),
        "tags": [],
        "image": "/images/novaexchangeupdatedlogo.png",
        "image_fit": "contain",
        "href": "https://novaexchange.eu",
        "is_external": True,
    },
    {
        "title": "RWA Oracle Scorecard",
        "description": "How verifiable is the on-chain data of tokenized assets?",
        "tags": ["7 tokens", "v0.1-draft"],
        "image": None,
        "header": "coat_check",
        "href": "/projects/rwa-scorecard",
        "is_external": False,
    },
]
