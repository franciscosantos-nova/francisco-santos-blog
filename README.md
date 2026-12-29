# Francisco Santos — personal site

Built with [Reflex](https://reflex.dev) (Python). Documents the journey into
RWA tokenization and on-chain finance.

## Project layout

```
my_site_kiko/
  config.py          site identity, tagline, social links, email
  theme.py            colors, fonts, spacing (single source of design truth)
  seo.py              title, description, canonical and social tags per page
  data/
    journey.py         journey timeline milestones
    projects.py          project cards shown on /projects
    rwa_scorecard.py      loads data/rwa_scorecard.json at compile time
    party.py              loads data/party/ and evaluates the bets
  utils/
    posts.py            loads & parses /posts/*.md
    images.py           paths of the images generated at build time
  components/
    navbar.py, footer.py, layout.py
    post_card.py, timeline_item.py, project_card.py, tag_pill.py
    party_charts.py, party_sections.py
    scorecard_cards.py, scorecard_methodology.py
  pages/
    index.py, journey.py, posts.py, post_detail.py, projects.py
    not_found.py, party.py
    rwa_scorecard.py, rwa_scorecard_how_we_assess.py, rwa_scorecard_token.py
  my_site_kiko.py     app entry point — registers all routes
assets/
  profile.jpg           old placeholder, not used
  images/                post cover images go here
  _redirects             Cloudflare Pages redirects
  robots.txt
data/
  rwa_scorecard.json    static snapshot copied in from the rwa-oracle-scorecard
                         repo's `python -m scorecard_data.export_snapshot`
  party/                 data for Still at the Party?
scripts/
  build_site.py          builds and checks the static site for deployment
  update_party.py        fetches the daily stablecoin data
  check_bets.py          logs the state of each bet
  notify_bets.py         opens an issue for each bet that needs a person
docs/                    design of Still at the Party?
tests/                   run with `python -m pytest -q`
.github/workflows/       tests, builds and deploys the site
```

## Running locally

Requirements: Python 3.11+ and either **Node.js (npm)** or Bun for the
frontend build.

> **Windows note:** on this machine, Bun's frontend dev server (used by
> Reflex's `@react-router/dev` tooling) hit a compatibility bug
> (`restartWithMergedOptions ... already restarted`) tied to how Bun handles
> the `--conditions=development` flag. The fix was installing Node.js and
> forcing npm with `REFLEX_USE_NPM=1`. If `reflex run` crashes with that
> error, do the same.

```bash
python -m venv .venv
.venv/Scripts/activate        # .venv\Scripts\Activate.ps1 on PowerShell
pip install -r requirements.txt

# first run only
reflex init

# Windows + Bun crash workaround, if needed:
#   set REFLEX_USE_NPM=1   (cmd)
#   $env:REFLEX_USE_NPM=1  (PowerShell)
#   export REFLEX_USE_NPM=1  (bash)

reflex run
```

The site is served at `http://localhost:3000` with the backend at
`http://localhost:8000`.

## Adding a post

Add a new Markdown file to `/posts`, e.g. `posts/my-new-post.md`:

```markdown
---
title: "My Post Title"
date: 2026-03-01
excerpt: "One or two sentences shown on the post card."
tags: ["rwa", "research"]
cover: "/images/my-new-post-cover.jpg"
slug: "my-new-post"
---

Your markdown body here. Supports headings, lists, blockquotes, code
blocks, images (`![alt](/images/foo.jpg)`), and raw HTML — including
`<iframe>` for Dune embeds, pasted directly into the markdown.
```

Put the cover image at `assets/images/my-new-post-cover.jpg` and reference
it as `/images/my-new-post-cover.jpg` (Reflex serves everything under
`assets/` from the site root). No code changes needed — the post appears
automatically on `/posts` and `/`, sorted newest first by `date`, and in the
sitemap.

The title, excerpt and cover are also used for search results and link
previews. The cover can be any size or format: the build makes a 1200x630 JPG
under 300 KB for previews and, for covers over 300 KB, a compressed version at
most 1600px wide for the site.
Images over 300 KB inside a post are compressed too. The originals stay in the
repo. Images that no page uses are not deployed.

Add `draft: true` to keep a post off the site until it is ready.

## Adding a journey milestone

Edit `my_site_kiko/data/journey.py` and add a dict at the position in the
list where it belongs (list is newest first):

```python
{
    "date": "2026-03",          # or "TODO" if not yet known
    "title": "Milestone title",
    "description": "What happened.",
    "image": None,               # or "/images/something.jpg"
    "image_alt": "",             # what the image shows, for screen readers
},
```

## Adding a project

Edit `my_site_kiko/data/projects.py` and add an entry:

```python
{
    "title": "Project title",
    "description": "One-line description.",
    "tags": ["tag one", "tag two"],   # [] for none
    "image": "/images/foo.jpg",        # or None
    "image_fit": "cover",              # "contain" for a logo that shouldn't be cropped
    "href": "https://example.com",     # external URL, or an internal route
    "is_external": True,
},
```

Shows up automatically on `/projects`.

### The RWA Oracle Scorecard sub-site

`/projects/rwa-scorecard` and everything under it (the ranking page, the
how-we-assess methodology page, and one page per tracked token) are built
from `data/rwa_scorecard.json`, a static snapshot copied in by hand from the
separate `rwa-oracle-scorecard` repo. To refresh it:

```bash
# in the rwa-oracle-scorecard repo
python -m scorecard_data.export_snapshot

# copy the result in here
cp /path/to/rwa-oracle-scorecard/snapshot.json data/rwa_scorecard.json
```

No code changes needed here afterward — `my_site_kiko/data/rwa_scorecard.py`
reads the JSON at compile time, and `my_site_kiko.py` registers one page per
token in it automatically.

## Site settings

Edit `my_site_kiko/config.py` to update your name, tagline, about text,
profile photo path, email, and social links (LinkedIn and GitHub).

## Still at the Party?

`/projects/still-at-the-party` is built from `data/party/`. The workflow writes
`daily.csv` and `bet_log.csv`; don't edit them by hand.

- **Add a figure:** add an entry to `data/party/manual.json` with its source, URL
  and period. Keep the old entries: the page uses the newest one for each `id`.
- **Resolve a bet:** the workflow opens a GitHub issue when a bet needs you. Check
  the source, then set `outcome` (`won`, `lost` or `void`), `resolved_on` and
  `evidence_url` in `data/party/bets.json`. Never change a claim, target, deadline
  or probability.

The rules and the reasons are in `docs/still-at-the-party.md`.

## Deploying

Push to `main`. The workflow in `.github/workflows/site.yml` runs the tests,
builds the site and deploys it to Cloudflare Pages, at
https://francisco-santos-blog.pages.dev. If the tests or the build fail, nothing
is deployed and the current site stays online.

The same workflow runs once a day to update the data, and commits it to `main`. So
run `git pull` before you start working, and don't deploy from your computer: the
next run would replace whatever isn't on `main`.

To check a build before pushing:

```bash
# Once per machine, to render SVG covers:
playwright install chromium

# Fails if any page is empty or is missing its title, description, canonical or
# social tags. Stop `reflex run` first: both write to .web.
python scripts/build_site.py

# To see the result exactly as Cloudflare serves it:
npx wrangler pages dev .web/build/client
```

The site has no backend: it is exported as static HTML, one prerendered file per
route. Don't run `reflex export --no-ssr`: it turns prerendering off, and crawlers
then see an empty page. Don't delete `404.html` either: without it, Cloudflare
answers unknown URLs with the home page and status 200.

The workflow needs two repository secrets, `CLOUDFLARE_API_TOKEN` and
`CLOUDFLARE_ACCOUNT_ID`.

## What still needs filling in

- `my_site_kiko/data/journey.py` — milestone dates marked `TODO`
- `my_site_kiko/data/projects.py` — add more projects as they come up
