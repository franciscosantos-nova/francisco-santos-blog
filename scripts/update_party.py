"""Fetches stablecoin data from DefiLlama and appends it to data/party/daily.csv.

    python scripts/update_party.py                 daily run
    python scripts/update_party.py --accept-jump   after checking a big move is real

The first run backfills the history from 2018. After that, stored rows never
change, except today's. If any check fails, nothing is written.
"""

from __future__ import annotations

import csv
import http.client
import json
import math
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAILY_PATH = ROOT / "data" / "party" / "daily.csv"
URL = "https://stablecoins.llama.fi/stablecoincharts/all"
FIRST_DAY = "2018-01-01"

# Column -> DefiLlama id. Ids, not symbols: Origin Dollar also uses "OUSD".
COINS = {"supply_usd": None, "usdt_usd": 1, "usdc_usd": 2, "ousd_usd": 443}
FIELDS = ["date", *COINS, "fetched_at"]

MAX_AGE_DAYS = 2
# Largest believable one-day move. In 2026 the real maximums were about
# 0.7% (supply), 0.9% (USDT), 2.8% (USDC) and 20% (Open USD).
MAX_MOVE = {"supply_usd": 0.05, "usdt_usd": 0.10, "usdc_usd": 0.10, "ousd_usd": 0.50}


class BadData(Exception):
    """The response can't be trusted, so nothing should be written."""


def fetch(coin_id: int | None, tries: int = 3) -> list[dict]:
    url = URL if coin_id is None else f"{URL}?stablecoin={coin_id}"
    request = urllib.request.Request(url, headers={"User-Agent": "still-at-the-party"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except (OSError, ValueError, http.client.HTTPException) as error:
            if attempt == tries - 1:
                raise BadData(f"{url}: {error}") from error
            time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def parse(payload: list[dict]) -> dict[str, float]:
    """{"2026-12-29": 278731234567.0, ...}, in US dollars."""
    if not isinstance(payload, list) or not payload:
        raise BadData("expected a list of daily records")
    series = {}
    for record in payload:
        try:
            day = datetime.fromtimestamp(int(record["date"]), timezone.utc).date()
            value = record["totalCirculatingUSD"].get("peggedUSD")
            number = None if value is None else float(value)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise BadData(f"unexpected record: {str(record)[:120]}") from error
        if number is None:
            continue
        if not math.isfinite(number):  # Python's JSON parser accepts NaN and Infinity
            raise BadData(f"{day}: value is {number}")
        series[day.isoformat()] = number
    return series


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def new_rows(series: dict[str, dict], stored: list[dict], fetched_at: str) -> list[dict]:
    """Every day from the last stored one on, so missed days are filled in."""
    start = stored[-1]["date"] if stored else FIRST_DAY
    today = fetched_at[:10]
    rows = []
    for day in sorted(series["supply_usd"]):
        if day < start or (day == start and stored and day != today):
            continue
        row = {"date": day, "fetched_at": fetched_at}
        for column in COINS:
            value = series[column].get(day)
            row[column] = f"{value:.0f}" if value else ""
        rows.append(row)
    return rows


def check(rows: list[dict], stored: list[dict], today: date, accept_jump: bool) -> None:
    latest = rows[-1] if rows else (stored[-1] if stored else None)
    if latest is None:
        raise BadData("no data at all")
    age = (today - date.fromisoformat(latest["date"])).days
    if age > MAX_AGE_DAYS:
        raise BadData(f"latest record is {age} days old ({latest['date']})")

    # Coins didn't exist for all of the backfill, so there only check the last day.
    for row in rows if stored else rows[-1:]:
        for column in COINS:
            if not row[column] or float(row[column]) <= 0:
                raise BadData(f"{row['date']}: {column} is missing or not positive")

    if accept_jump or not stored or not rows:
        return
    earlier = [r for r in stored if r["date"] < rows[0]["date"]][-1:]
    chain = earlier + rows
    for before, after in zip(chain, chain[1:]):
        for column, limit in MAX_MOVE.items():
            if not before[column]:
                continue
            move = float(after[column]) / float(before[column]) - 1
            if abs(move) > limit:
                raise BadData(f"{after['date']}: {column} moved {move:+.1%} in a day")


def merge(stored: list[dict], rows: list[dict]) -> list[dict]:
    replaced = {row["date"] for row in rows}
    return [r for r in stored if r["date"] not in replaced] + rows


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def update(path: Path, get=fetch, now: datetime | None = None, accept_jump=False) -> int:
    now = now or datetime.now(timezone.utc)
    stored = read_rows(path)
    series = {column: parse(get(coin_id)) for column, coin_id in COINS.items()}
    rows = new_rows(series, stored, now.isoformat(timespec="seconds"))
    check(rows, stored, now.date(), accept_jump)
    if rows:
        write_rows(path, merge(stored, rows))
    return len(rows)


def main() -> int:
    try:
        count = update(DAILY_PATH, accept_jump="--accept-jump" in sys.argv[1:])
    except BadData as error:
        print(f"error: {error}\nnothing was written", file=sys.stderr)
        return 1
    print(f"wrote {count} day(s) to {DAILY_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
