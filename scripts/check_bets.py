"""Checks every bet against the latest data and logs the answer.

    python scripts/check_bets.py

Adds one row per bet per day to data/party/bet_log.csv. The log is only a
record: scripts/notify_bets.py asks for a person when a bet needs one.
"""

from __future__ import annotations

import csv
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from my_site_kiko.data.party import (  # noqa: E402
    PARTY_DIR,
    evaluate,
    load_daily,
    load_json,
)

LOG_PATH = PARTY_DIR / "bet_log.csv"
FIELDS = ["date", "bet", "state", "value", "as_of"]


def check(bets, daily, manual, today: date, log: list[dict]) -> list[dict]:
    """The log with today's rows added or replaced."""
    day = today.isoformat()
    log = [row for row in log if row["date"] != day]
    for bet in bets:
        verdict = evaluate(bet, daily, manual, today)
        value = "" if verdict.value is None else f"{verdict.value:.4f}".rstrip("0").rstrip(".")
        log.append(
            dict(zip(FIELDS, [day, bet["id"], verdict.state, value, verdict.as_of or ""]))
        )
    return log


def main() -> int:
    log = []
    if LOG_PATH.exists():
        with LOG_PATH.open(encoding="utf-8", newline="") as file:
            log = list(csv.DictReader(file))
    today = datetime.now(timezone.utc).date()
    log = check(load_json("bets.json"), load_daily(), load_json("manual.json"), today, log)
    with LOG_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(log)

    for row in log:
        if row["date"] == today.isoformat():
            print(f"{row['bet']:<28} {row['state']:<14} {row['value']} ({row['as_of']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
