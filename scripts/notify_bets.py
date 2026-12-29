"""Opens a GitHub issue for every bet that needs a person.

    python scripts/notify_bets.py

That is a bet that looks won or lost, or that is still open the day after its
deadline. A bet that already has an issue, open or closed, with its id in the
title is skipped. GitHub is the only memory, so an issue that could not be
created is tried again on the next run.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from my_site_kiko.data.party import evaluate, load_daily, load_json  # noqa: E402


def gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args], check=True, stdout=subprocess.PIPE, encoding="utf-8", timeout=60
    ).stdout


def needs_person(bets, daily, manual, today: date) -> list[tuple[dict, str]]:
    """Each bet that a person has to look at, and why."""
    waiting = []
    for bet in bets:
        if bet["outcome"] != "open":
            continue
        verdict = evaluate(bet, daily, manual, today)
        if verdict.state.startswith("looks_"):
            result = verdict.state.removeprefix("looks_")
            waiting.append((bet, f"It looks {result}: {verdict.value:.12g} on {verdict.as_of}."))
        elif today.isoformat() > bet["deadline"]:
            waiting.append((bet, f"The deadline, {bet['deadline']}, has passed and it is still open."))
    return waiting


def notify(waiting: list[tuple[dict, str]], gh) -> int:
    """Create the missing issues. Returns how many could not be created."""
    if not waiting:
        return 0
    issues = json.loads(gh("issue", "list", "--state", "all", "--limit", "10000", "--json", "title"))
    failed = 0
    for bet, reason in waiting:
        same_id = re.compile(rf"(?<![\w-]){re.escape(bet['id'])}(?![\w-])")
        if any(same_id.search(issue["title"]) for issue in issues):
            continue
        body = (
            f"{bet['title']}: {bet['claim']}\n\n{reason}\n\n"
            "Check the source, then set outcome, resolved_on and evidence_url in data/party/bets.json."
        )
        try:
            gh("issue", "create", "--title", f"Bet to decide: {bet['id']}", "--body", body)
            print(f"opened an issue for {bet['id']}")
        except (OSError, subprocess.SubprocessError) as error:
            failed += 1
            print(f"::error::No issue for {bet['id']}: {error}", file=sys.stderr)
    return failed


def main() -> int:
    today = datetime.now(timezone.utc).date()
    waiting = needs_person(load_json("bets.json"), load_daily(), load_json("manual.json"), today)
    print(f"{len(waiting)} bet(s) need a person")
    try:
        return 1 if notify(waiting, gh) else 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"::error::Could not read the issues on GitHub: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
