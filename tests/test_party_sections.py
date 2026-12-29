from datetime import date

import pytest

from my_site_kiko.components.party_sections import (
    _progress,
    bets_html,
    charts_intro_html,
    comparison_html,
    confidence_html,
    long_bets_html,
    money,
)
from my_site_kiko.data.party import Day, Verdict, load_json

TODAY = date(2026, 12, 29)
DAILY = [Day("2026-12-29", 278.73e9, 169.13e9, 69.17e9, 1.527e9)]
MANUAL = load_json("manual.json")


def bets(**changes):
    """The real bets, still open, with changes applied to all of them."""
    start = {"outcome": "open", "resolved_on": None, "evidence_url": None, "probability": None}
    return [{**b, **start, **changes} for b in load_json("bets.json")]


def test_money():
    assert [money(v) for v in (1.527e9, 5e9, 278.73e9, 683e9, 1e12)] == [
        "$1.5B", "$5B", "$278.7B", "$683B", "$1T",
    ]


def test_bets_on_launch_day():
    html = bets_html(bets(), DAILY, MANUAL, TODAY)
    for text in (
        "0 of 5 decided", "June 30, 2027", "Needs 11% more.", "5.5 points of room.",
        "Needs to grow 3.3 times.", "About $57B a month now. It takes about $83B.",
        "183 days left", "Holding",
    ):
        assert text in html
    assert "My odds" not in html and "odds never change" not in html


def test_odds_show_once_set():
    html = bets_html(bets(probability=0.7), DAILY, MANUAL, TODAY)
    assert html.count("My odds: 70%") == 5 and "odds never change" in html


def test_decided_bets_show_score_and_evidence():
    done = bets(
        probability=0.8, outcome="won", resolved_on="2027-12-24", evidence_url="https://example.com/a?b=1&c=2"
    )
    html = bets_html(done, DAILY, MANUAL, date(2027, 12, 26))
    assert "5 of 5 won" in html and "Brier score: 0.04" in html
    assert 'href="https://example.com/a?b=1&amp;c=2"' in html and "Decided Dec 24, 2027" in html


def test_a_crossed_line_waits_for_a_person():
    daily = [Day("2027-03-01", 311e9, 169e9, 69e9, 1.6e9)]
    html = bets_html(bets(), daily, MANUAL, date(2027, 3, 1))
    assert "Looks won, checking" in html and "0 of 5 decided" in html


def test_unsafe_text_is_escaped():
    risky = bets()
    risky[0].update(title="<script>", outcome="won", resolved_on="2027-01-01", evidence_url="javascript:x")
    html = bets_html(risky, DAILY, MANUAL, TODAY)
    assert "<script>" not in html and "javascript:" not in html


@pytest.mark.parametrize("day,late", [(date(2027, 1, 1), False), (date(2027, 1, 2), True)])
def test_delay_notice(day, late):
    assert ("Data delayed since December 29, 2026" in charts_intro_html(DAILY, day)) is late


def test_every_manual_figure_has_a_source():
    for entry in MANUAL:
        assert entry["source"] and entry["period"] and entry["url"].startswith("https://")


def test_page_survives_missing_data():
    assert "No data" in bets_html(bets(), [], [], TODAY)
    for html in (comparison_html([]), long_bets_html([]), confidence_html([], [])):
        assert html


@pytest.mark.parametrize(
    "supply,expected",
    [(278.7e9, "Needs 11% more."), (309e9, "Needs 0.3% more."), (309.99e9, "Needs less than 0.1% more.")],
)
def test_a_bet_close_to_the_line_never_needs_zero_percent(supply, expected):
    bet = next(b for b in load_json("bets.json") if b["id"] == "2027-supply-310b")
    verdict = Verdict("not_there_yet", supply, "2027-06-01")
    assert _progress(bet, verdict, date(2027, 6, 1))[1] == expected


@pytest.mark.parametrize(
    "today,expected",
    [("2027-06-29", "1 day left"), ("2027-06-30", "Last day"), ("2027-07-01", "Time's up")],
)
def test_the_deadline_day_still_counts(today, expected):
    bet = next(b for b in load_json("bets.json") if b["id"] == "2027-banks-late")
    assert _progress(bet, Verdict("waiting"), date.fromisoformat(today))[0] == expected
