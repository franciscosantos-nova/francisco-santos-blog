import json
from datetime import date
from subprocess import CalledProcessError

import pytest

from my_site_kiko.data.party import Day, load_json
from scripts import notify_bets
from scripts.notify_bets import needs_person, notify

BETS = load_json("bets.json")
MANUAL = load_json("manual.json")


def day(when, supply=280e9):
    return Day(when, supply, 169e9, 69e9, 1.5e9)


def ids(bets, daily, today, manual=MANUAL):
    return [bet["id"] for bet, _ in needs_person(bets, daily, manual, date.fromisoformat(today))]


class GitHub:
    """A stand-in for the gh command."""

    def __init__(self, titles=(), broken=()):
        self.titles, self.broken = list(titles), broken

    def __call__(self, *args):
        if args[:2] == ("issue", "list"):
            assert args[args.index("--state") + 1] == "all"
            return json.dumps([{"title": title} for title in self.titles])
        title = args[args.index("--title") + 1]
        if any(bet in title for bet in self.broken):
            raise CalledProcessError(1, "gh")
        self.titles.append(title)
        return ""


def test_nothing_to_decide_yet():
    assert ids(BETS, [day("2026-12-29")], "2026-12-29") == []


def test_a_bet_that_looks_won_needs_a_person():
    assert ids(BETS, [day("2027-06-01", 311e9)], "2027-06-01") == ["2027-supply-310b"]


@pytest.mark.parametrize(
    "deadline,after,bet",
    [("2027-06-30", "2027-07-01", "2027-banks-late"), ("2027-11-30", "2027-12-01", "2027-payments-1t")],
)
def test_an_open_bet_needs_a_person_the_day_after_the_deadline(deadline, after, bet):
    assert bet not in ids(BETS, [day(deadline)], deadline)
    assert bet in ids(BETS, [day(after)], after)


def test_a_missing_reading_on_the_deadline_needs_a_person():
    assert "2027-top2-80pct" in ids(BETS, [day("2027-12-23")], "2027-12-25")


def test_a_resolved_bet_needs_nobody():
    done = [{**b, "outcome": "won", "resolved_on": "2027-07-01"} for b in BETS]
    assert ids(done, [day("2027-06-01", 311e9)], "2028-01-01") == []


def test_one_issue_per_bet_open_or_closed():
    github = GitHub()
    waiting = needs_person(BETS, [day("2027-12-25")], MANUAL, date(2027, 12, 25))
    assert len(waiting) == 5
    assert notify(waiting, github) == 0
    assert all(any(b["id"] in title for title in github.titles) for b in BETS)
    assert notify(waiting, github) == 0
    assert len(github.titles) == 5


def test_a_longer_id_is_not_the_same_bet():
    github = GitHub(["Bet to decide: 2027-banks-late-2"])
    waiting = needs_person(BETS, [day("2027-07-01")], MANUAL, date(2027, 7, 1))
    notify(waiting, github)
    assert len(github.titles) == 2


def test_a_failure_does_not_stop_the_others_and_is_tried_again():
    github = GitHub(broken=["2027-banks-late"])
    waiting = needs_person(BETS, [day("2027-12-25")], MANUAL, date(2027, 12, 25))
    assert notify(waiting, github) == 1
    assert len(github.titles) == 4
    github.broken = ()
    assert notify(waiting, github) == 0
    assert len(github.titles) == 5


def test_no_call_to_github_when_nothing_is_waiting():
    def gh(*args):
        raise AssertionError("should not be called")

    assert notify([], gh) == 0


def test_the_script_fails_when_github_does(monkeypatch):
    def gh(*args):
        raise CalledProcessError(1, "gh")

    waiting = [(BETS[0], "why")]
    monkeypatch.setattr(notify_bets, "gh", gh)
    monkeypatch.setattr(notify_bets, "needs_person", lambda *args: waiting)
    assert notify_bets.main() == 1
