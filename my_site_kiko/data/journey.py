"""Journey timeline milestones — newest first.

Add a new milestone by adding a dict at the top of MILESTONES. The date is shown
on the page as written, so add a milestone only once you know it.

Each milestone supports:
    date: str            shown as written, e.g. "March 2026"
    title: str
    description: str
    image: str | None     path under assets/, e.g. "/images/foo.jpg"
    image_alt: str        what the image shows, for screen readers
"""

MILESTONES = [
    {
        "date": "October 2026",
        "title": "Started writing about RWA and stablecoins",
        "description": (
            "Began publishing writing on Real World Asset tokenization, "
            "stablecoins and on-chain finance as a way to learn in public."
        ),
        "image": None,
    },
    {
        "date": "September 2026",
        "title": "Research at Wonder Payment (Hong Kong fintech)",
        "description": "Remote research work for Wonder Payment, a Hong Kong-based fintech.",
        "image": "/images/wonder_payment.jpg",
        "image_alt": "A Wonder card terminal and a phone showing a payment, next to the Wonder and Octopus logos",
    },
    {
        "date": "July 2026",
        "title": "Audit summer internship at PwC Portugal",
        "description": "Summer internship in the Audit practice at PwC Portugal.",
        "image": "/images/pwc_internship.jpeg",
        "image_alt": "Five people in front of a building with the PwC logo",
    },
    {
        "date": "January 2026",
        "title": "Built NovaExchange",
        "description": (
            "Built NovaExchange, an international mobility platform written in "
            "Python, funded by the Haddad Institute and implemented at Nova SU "
            "(novaexchange.eu)."
        ),
        "image": "/images/prototypingnovaexchange.jpg",
        "image_alt": "Prototyping Fund poster about NovaExchange, Spring 2026",
    },
    {
        "date": "September 2025",
        "title": "Joined Nova SBE",
        "description": (
            "Started my studies at Nova School of Business and Economics, "
            "the starting point of the path into finance and technology."
        ),
        "image": "/images/nova_sbe.jpg",
        "image_alt": "Nova SBE campus under a clear blue sky",
    },
]
