"""Data and bet logic for /projects/still-at-the-party.

Plain Python with no Reflex import, so it runs in tests and in scripts.
Everything is read at build time from data/party/.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PARTY_DIR = Path(__file__).resolve().parents[2] / "data" / "party"
STALE_AFTER_DAYS = 3

STATE_LABELS = {
    "not_there_yet": "Not there yet",
    "holding": "Holding",
    "waiting": "Waiting",
    "looks_won": "Looks won, checking",
    "looks_lost": "Looks lost, checking",
    "won": "Won",
    "lost": "Lost",
    "void": "Can't be judged",
}


@dataclass(frozen=True)
class Day:
    date: str
    supply_usd: float | None
    usdt_usd: float | None
    usdc_usd: float | None
    ousd_usd: float | None

    @property
    def top2_share(self) -> float | None:
        """USDT and USDC as a percentage of all dollar stablecoins."""
        if not (self.supply_usd and self.usdt_usd and self.usdc_usd):
            return None
        return (self.usdt_usd + self.usdc_usd) / self.supply_usd * 100


@dataclass(frozen=True)
class Verdict:
    state: str
    value: float | None = None
    as_of: str | None = None


def load_daily(path: Path = PARTY_DIR / "daily.csv") -> list[Day]:
    if not path.exists():
        return []
    columns = ("supply_usd", "usdt_usd", "usdc_usd", "ousd_usd")
    with path.open(encoding="utf-8", newline="") as file:
        return [
            Day(row["date"], *(float(row[c]) if row[c] else None for c in columns))
            for row in csv.DictReader(file)
        ]


def load_json(name: str) -> list[dict]:
    return json.loads((PARTY_DIR / name).read_text(encoding="utf-8"))


def series(daily: list[Day], metric: str) -> list[tuple[str, float]]:
    return [(d.date, v) for d in daily if (v := getattr(d, metric)) is not None]


def is_stale(daily: list[Day], today: date) -> bool:
    if not daily:
        return True
    return (today - date.fromisoformat(daily[-1].date)).days > STALE_AFTER_DAYS


def _met(bet: dict, value: float) -> bool:
    return {">": value > bet["target"], ">=": value >= bet["target"]}[bet["op"]]


def evaluate(bet: dict, daily: list[Day], manual: list[dict], today: date) -> Verdict:
    """What the data says about a bet today.

    The data alone never gives "won" or "lost", only "looks_won" or
    "looks_lost". Those become final when a person sets `outcome` in bets.json.
    """
    if bet["rule"] == "manual_event":
        final = bet["outcome"] if bet["outcome"] != "open" else "waiting"
        return Verdict(final, None, bet["resolved_on"])

    deadline = bet["deadline"]
    over = today.isoformat() > deadline

    if bet["rule"] == "manual_value":
        entries = sorted(
            (m for m in manual if m["id"] == bet["metric"]), key=lambda m: m["period_end"]
        )
        judged = [m for m in entries if m["period_end"] == deadline]
        if not entries:
            verdict = Verdict("waiting")
        elif judged:
            entry = judged[-1]
            state = "looks_won" if _met(bet, entry["value"]) else "looks_lost"
            verdict = Verdict(state, entry["value"], entry["period_end"])
        else:
            entry = entries[-1]
            verdict = Verdict(
                "waiting" if over else "not_there_yet", entry["value"], entry["period_end"]
            )
    else:
        points = [p for p in series(daily, bet["metric"]) if p[0] <= deadline]
        verdict = _evaluate_daily(bet, points, over)

    if bet["outcome"] != "open":
        return Verdict(bet["outcome"], verdict.value, bet["resolved_on"] or verdict.as_of)
    return verdict


def _evaluate_daily(bet: dict, points: list[tuple[str, float]], over: bool) -> Verdict:
    if not points:
        return Verdict("waiting")
    day, value = points[-1]
    complete = over and day == bet["deadline"]  # there is data up to the deadline

    if bet["rule"] == "any_day":
        for when, reading in points:
            if when > bet["made_on"] and _met(bet, reading):
                return Verdict("looks_won", reading, when)
        if complete:
            return Verdict("looks_lost", value, day)
        return Verdict("waiting" if over else "not_there_yet", value, day)

    if bet["rule"] == "on_deadline":
        if complete:
            return Verdict("looks_won" if _met(bet, value) else "looks_lost", value, day)
        if over:
            return Verdict("waiting", value, day)
        return Verdict("holding" if _met(bet, value) else "not_there_yet", value, day)

    raise ValueError(f"unknown rule: {bet['rule']}")


def brier(bets: list[dict]) -> float | None:
    """Mean of (probability - result)^2 over decided bets. Lower is better."""
    scores = [
        (bet["probability"] - (bet["outcome"] == "won")) ** 2
        for bet in bets
        if bet["outcome"] in ("won", "lost") and bet["probability"] is not None
    ]
    return sum(scores) / len(scores) if scores else None


def last_per_period(points: list[tuple[str, float]], length: int) -> list[tuple[str, float]]:
    """Last reading of each month (length=7) or year (length=4)."""
    latest = {day[:length]: (day, value) for day, value in points}
    return list(latest.values())
