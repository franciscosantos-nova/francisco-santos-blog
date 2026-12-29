# Still at the Party? Architecture for v1

Save as `docs/still-at-the-party.md` in the `francisco-santos-blog` repo.

**What it is.** A page at `/projects/still-at-the-party` that tracks who kept using stablecoins while crypto fell, and scores the bets published on the blog. It updates itself once a day.

**Done means:** the page is live, supply, USDT + USDC share and Open USD refresh daily with nobody touching a laptop, and every number shows its source and date.

## 1. Decisions

| Decision | Why |
|---|---|
| Lives inside the existing blog repo | Reuses the theme, layout, SEO checks and build. No second site to maintain. |
| No backend and no Reflex State | The app already runs with `enable_state=False`. All data is read from files at build time, as in the RWA Scorecard. |
| Data is stored in git as CSV and JSON | Free, no database, and git history proves when each bet was made and each number recorded. |
| One GitHub Actions workflow fetches, tests, builds and deploys | The site is deployed today with `wrangler pages deploy` from a laptop, so a data commit alone would not update it. |
| Charts are SVG strings built in Python | They prerender into the HTML and pass `build_site.py`. The posts already use inline SVG. No chart library. |
| Reflex is pinned to an exact version | `requirements.txt` says `reflex>=0.9.12`. A clean install on Dec 29, 2026 picked 0.12.1, not 0.9.12. |

Tested on Linux on Dec 29, 2026: `python scripts/build_site.py` passes with Reflex 0.9.12 and with 0.12.1, in about 11 seconds each. It needs Chromium, because two post covers are SVG.

**Already written and tested:** the data update, bet checks, daily log and charts. The 36 tests pass, and a test page with the charts builds inside a copy of the blog. **Not tested yet:** the live API call from Python, and the workflow on GitHub.

## 2. Data flow

```
DefiLlama API          Allium, surveys, news
     | daily                | by hand
     v                      v
scripts/update_party.py   data/party/manual.json   data/party/bets.json
     | validates            |                          |
     v                      |                          |
data/party/daily.csv        |                          |
     +----------------------+--------------------------+
                            v
              my_site_kiko/data/party.py     loads, computes, evaluates bets
                            v
              pages/party.py + components     Reflex page
                            v
              scripts/build_site.py           prerenders and checks
                            v
              wrangler pages deploy           Cloudflare Pages
```

If the data update fails, the site is still rebuilt with the last good data, so it can show the delay notice, and the run is marked as failed. If a test or the build fails, nothing is deployed and the last good page stays online.

## 3. Files

New:

```
data/party/
  daily.csv                 written only by the script
  manual.json               figures typed in by hand, with source and period
  bets.json                 the bets and their rules
  bet_log.csv               one row per bet per day, written only by the script
scripts/update_party.py     fetch, validate, write daily.csv
scripts/check_bets.py       check every bet, write bet_log.csv
my_site_kiko/
  data/party.py             pure Python, no Reflex import, so it is easy to test
  components/party_charts.py
  components/party_cards.py
  pages/party.py
tests/
  test_update_party.py
  test_party.py
.github/workflows/site.yml
```

Changed:

- `my_site_kiko/my_site_kiko.py`: register the route with `page_meta()`.
- `my_site_kiko/data/projects.py`: add the project card.
- `requirements.txt`: pin exact versions.
- `AGENTS.md`: one line pointing here, placed outside the Reflex managed block.
- `README.md`: new deploy process, how to add a manual figure, how to resolve a bet.

## 4. Automatic data

All four come from `https://stablecoins.llama.fi/stablecoincharts/all`, field `totalCirculatingUSD.peggedUSD`:

| Field | Parameter |
|---|---|
| `supply_usd` | none |
| `usdt_usd` | `?stablecoin=1` |
| `usdc_usd` | `?stablecoin=2` |
| `ousd_usd` | `?stablecoin=443` |

Each call returns the full daily history, so the charts have real data from day one.

No key is needed.

**Traps**

- Match coins by **id, not symbol**. Two coins use the symbol OUSD: Open USD (443) and Origin Dollar (23).
- Share = (`usdt_usd` + `usdc_usd`) / `supply_usd`, all from this endpoint. The `/stablecoins` list gives a different total ($280.3B against $278.7B on Dec 29), so never mix the two.
- Do not use `/stablecoin/1`. It returns 22 MB.
- Call the API from Python, never from the visitor's browser.

`daily.csv` columns: `date,supply_usd,usdt_usd,usdc_usd,ousd_usd,fetched_at`. Whole dollars. `date` is the UTC date of the API's last supply record.

**Writing rules**

1. Past rows never change. DefiLlama can revise its history; this file keeps what was recorded on the day.
2. Running twice on the same date replaces only that date's row.
3. The first run backfills from Jan 1, 2018. A coin's column stays empty before it existed.
4. Missed days are filled in by the next run.

**Validation.** Exit with an error and write nothing if:

- a field is missing, zero or negative
- the API's last record is more than 2 days old
- in one day, supply moves more than 5%, USDT or USDC more than 10%, or Open USD more than 50%

`--accept-jump` skips only the last check, for use after checking the move is real. In 2026 the largest real one-day moves were about 0.7% (supply), 0.9% (USDT), 2.8% (USDC) and 20% (Open USD).

## 5. Manual data

`manual.json` is a list. Add a new entry for each new figure and keep the old ones.

```json
{
  "id": "payments_12m",
  "value": 683000000000,
  "unit": "usd",
  "period_start": "2025-12-01",
  "period_end": "2026-11-30",
  "change_pct": 46,
  "source": "Allium, State of Onchain Finance: 2027 Outlook",
  "url": "https://www.allium.so/reports/state-of-onchain-finance-2027-outlook",
  "published": "2026-12-17",
  "confidence": "medium",
  "confidence_reason": "One company's estimate."
}
```

Other entries for v1: tokenized assets (+84%, $34B), supply change in the same report (-7%), NFT sales (-70%), companies that have used stablecoins (EY-Parthenon, 18%), treasury teams using or testing them (AFP, 1%), and Allium's January to August payments range ($401B to $527B).

Confidence levels:

- **High:** counted on public blockchains.
- **Medium:** one company's estimate, or a second-hand figure.
- **Low:** surveys that disagree.

## 6. Bets

```json
{
  "id": "2027-payments-1t",
  "title": "The beer wins anyway",
  "claim": "Payments reach $1 trillion in the 12 months to November 2027.",
  "post": "/posts/stablecoins-in-2026-fewer-tickets-more-beer",
  "made_on": "2026-12-24",
  "deadline": "2027-11-30",
  "probability": null,
  "rule": "manual_value",
  "metric": "payments_12m",
  "op": ">=",
  "target": 1000000000000,
  "outcome": "open",
  "resolved_on": null,
  "evidence_url": null
}
```

| Bet | Metric | Rule | Target | Deadline |
|---|---|---|---|---|
| The tickets come back | `supply_usd` | `any_day` | > $310B | Dec 24, 2027 (proposed) |
| The beer wins anyway | `payments_12m` | `manual_value` | >= $1T | Period ending Nov 30, 2027 |
| The two big booths stay big | `top2_share` | `on_deadline` | > 80% | Dec 24, 2027 (proposed) |
| The card networks' booth gets a real queue | `ousd_usd` | `any_day` | > $5B | Dec 24, 2027 (proposed) |
| The banks are late | none | `manual_event` | No launch | Jun 30, 2027 |

What each rule means:

- `any_day`: won the first day the metric crosses the target. Lost if the deadline passes first.
- `on_deadline`: only the value on the deadline counts.
- `manual_value`: decided by the `manual.json` entry whose `period_end` equals the deadline.
- `manual_event`: decided by hand, with a link as evidence.

`evaluate(bet, metrics, today)` returns a state. Open bets are `not_there_yet`, `holding` or `waiting`. When the data decides one, it becomes `looks_won` or `looks_lost`. Final states are `won`, `lost` and `void`. `void` is for a bet that cannot be judged, for example if Allium stops publishing the figure.

Every day, `check_bets.py` logs the state of each bet. When one starts to look decided, the workflow opens a GitHub issue. A person confirms it by setting `outcome`, `resolved_on` and `evidence_url`. The page never declares a win by itself.

**Never edit** `claim`, `target`, `deadline` or `probability` after launch. A changed mind is a new bet.

**Score.** Once a bet is resolved, show the Brier score: the average of (probability - result)², where result is 1 or 0. Lower is better; always saying 50% scores 0.25.

The three 2030 bets go on the page as text in v1. The RWA one has no measurable target yet.

## 7. Page

Order, following the prototype:

1. Title and what stayed or left in 2026 (diverging bars)
2. Charts: supply, USDT + USDC share and Open USD, by day (90 days), month (12 months) and year (since 2018)
3. The five bets: value today, target, probability, state
4. The 2030 bets and the promise
5. How sure we can be: the disagreeing sources
6. Sources table: number, source, date, update method, confidence

Rules:

- Use `theme.py` tokens. No new colors except one amber for declines.
- Every number shows an "as of" date taken from the data, never from the build time.
- If `daily.csv` is more than 3 days old, show "Data delayed since ..." next to the automatic figures.
- State is always shown in words, not only color.
- Every SVG has an `aria-label` with its main finding.
- Must work at 360 px wide.
- No hover in v1. Label the key points directly on the chart.
- Chart tabs are radio buttons and CSS, with no JavaScript. Titles are computed from the data at each build.
- Payments get no daily chart: Allium publishes them in reports.

## 8. Workflow

`.github/workflows/site.yml`. Check the current major version of each action before using it.

```yaml
name: site

on:
  push:
    branches: [main]
  schedule:
    - cron: "17 7 * * *" # UTC, away from the start of the hour
  workflow_dispatch:

permissions:
  contents: write
  issues: write

concurrency:
  group: site
  cancel-in-progress: false

jobs:
  site:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.13"
          cache: pip
      - uses: actions/setup-node@v6
        with:
          node-version: "22"
      - run: pip install -r requirements.txt pytest
      - run: playwright install --with-deps chromium

      # If this fails, the site is still rebuilt, so the page can say its data is
      # delayed. The last step then fails the run, so the problem gets noticed.
      - name: Update data
        id: update
        if: github.event_name != 'push'
        continue-on-error: true
        run: python scripts/update_party.py
      - name: Check bets
        id: bets
        if: github.event_name != 'push'
        run: python scripts/check_bets.py

      - run: python -m pytest -q
      - run: python scripts/build_site.py

      - name: Save data
        if: github.event_name != 'push'
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add data/party/daily.csv data/party/bet_log.csv
          git diff --cached --quiet || git commit -m "data: daily update"
          git pull --rebase
          git push

      - name: Ask for confirmation of a decided bet
        if: steps.bets.outputs.decided != ''
        env:
          GH_TOKEN: ${{ github.token }}
          DECIDED: ${{ steps.bets.outputs.decided }}
        run: gh issue create --repo "$GITHUB_REPOSITORY" --title "A bet looks decided" --body "$DECIDED. Check the source, then set outcome, resolved_on and evidence_url in data/party/bets.json."

      - uses: cloudflare/wrangler-action@v4
        with:
          apiToken: ${{ secrets.CLOUDFLARE_API_TOKEN }}
          accountId: ${{ secrets.CLOUDFLARE_ACCOUNT_ID }}
          command: pages deploy .web/build/client --project-name=francisco-santos-blog --branch=main

      - name: Report a failed data update
        if: steps.update.outcome == 'failure'
        run: |
          echo "::error::Data update failed. The page still shows the last good data."
          exit 1
```

**Francisco does this part himself:** create a Cloudflare API token with only the "Cloudflare Pages: Edit" permission, then add it and the account ID as repository secrets on GitHub. Never paste the token into Claude Code, a file or a chat.

**After this goes live:**

- Stop deploying from the laptop. The daily run deploys `main`, so anything not pushed disappears from the site the next morning.
- Run `git pull` before starting work, because the bot commits every day.
- GitHub can delay or drop scheduled runs. The "as of" date and the delay notice cover that.

## 9. Tests

- Fetching: asks for Open USD by id, and rejects unexpected responses.
- Validation: missing field, old record and a 6% supply jump each fail and leave the CSV untouched.
- Writing: a second run on the same date gives one row; older rows stay identical.
- `evaluate`: every rule, one day before, on, and one day after the deadline.
- `any_day`: a target crossed in June still counts when the metric falls back by December.
- `bets.json`: unique ids, valid dates, probability empty or between 0 and 1.

## 10. Two-day plan

Work through one block at a time. Commit after each, and don't start the next until its check passes.

### Day 1: the machine

| Block | Work | Check |
|---|---|---|
| 1 | Pin versions. Add the workflow without the data steps. Add the secrets. | A push to `main` deploys the current site, unchanged. |
| 2 | Add the supplied files except the workflow. Run `update_party.py` once. | Tests pass. `daily.csv` has every day since 2018. |
| 3 | Fill in `manual.json` and the odds in `bets.json`. Run `check_bets.py`. | All five bets show the expected state. |
| 4 | Replace the workflow with the full one supplied. | A manual run commits a row and deploys. |

### Day 2: the page

| Block | Work | Check |
|---|---|---|
| 5 | Bet cards and the other sections. The charts are done. | They match the prototype at 360 px and 1100 px. |
| 6 | Page, route, project card. | `build_site.py` passes. |
| 7 | Check every number against its source. Fix the issues below. | No number without a source and date. |
| 8 | Launch and write a short post. | The next morning's run works by itself. |

Short on time? Cut in this order: disagreeing-sources section, 2030 section, Brier score. Never cut validation, tests or "as of" dates.

### First prompt for Claude Code

> Read AGENTS.md and docs/still-at-the-party.md. We are doing block 1 only. Before editing, tell me which Reflex version is installed in my local venv and pin that one. Then add the workflow with only the checkout, setup, install, build and Cloudflare steps. Do not change any page. Run scripts/build_site.py and show me the result. List what I need to do myself in Cloudflare and GitHub.

For later blocks:

> Read docs/still-at-the-party.md. Do block N only. Write the tests first, then the code. Run the tests and scripts/build_site.py. Stop when the block's check passes and show me the evidence.

## 11. Settle before launch

- [ ] A probability for each of the five bets.
- [ ] The deadline for the three bets marked "proposed".
- [ ] First bet: the target is $310B, as in the post. DefiLlama showed the May peak at $312.3B on Dec 29. Keep $310B?
- [ ] A measurable target for the 2030 RWA bet.
- [ ] In the stablecoin post, payments are at most 13% of $4.0T (about $520B), but also $683B (17%). Check the Allium report.
- [ ] RWA growth is 69% in one post and 84% in another. Explain the difference.

## 12. Not in v1

- **v2:** source comparison page, list of bank stablecoins, payments against trading.
- **v3:** supply by blockchain, available from DefiLlama.
- **Not planned:** active addresses, a separate research notes section, user accounts, live data in the browser.
- **Separate job:** automating the RWA Scorecard. Its data comes from another repo, so this workflow does not refresh it.
