from datetime import date

import pytest

from my_site_kiko.components.party_charts import charts_html
from my_site_kiko.data.party import (
    STATE_LABELS,
    Day,
    brier,
    evaluate,
    last_per_period,
    load_json,
)
from scripts.check_bets import check

DEADLINE = "2027-12-24"


def bet(rule, metric, target, op=">", **extra):
    return {
        "id": "b", "title": "Bet", "made_on": "2026-12-24", "deadline": DEADLINE,
        "rule": rule, "metric": metric, "op": op, "target": target,
        "outcome": "open", "resolved_on": None, "probability": None, **extra,
    }


def day(when, supply=280e9, usdt=169e9, usdc=69e9, ousd=1.5e9):
    return Day(when, supply, usdt, usdc, ousd)


SUPPLY = bet("any_day", "supply_usd", 310e9)
SHARE = bet("on_deadline", "top2_share", 80)
PAYMENTS = bet("manual_value", "payments_12m", 1e12, ">=", deadline="2027-11-30")


def paid(value, end):
    return {"id": "payments_12m", "value": value, "period_end": end}


def state(b, daily=(), manual=(), today="2027-06-01"):
    return evaluate(b, list(daily), list(manual), date.fromisoformat(today)).state


def test_any_day_open():
    assert state(SUPPLY, [day("2027-06-01")]) == "not_there_yet"


def test_any_day_counts_even_if_it_falls_back():
    daily = [day("2027-06-01", 311e9), day(DEADLINE, 290e9)]
    verdict = evaluate(SUPPLY, daily, [], date(2028, 1, 1))
    assert (verdict.state, verdict.as_of) == ("looks_won", "2027-06-01")


def test_any_day_ignores_days_before_the_bet():
    assert state(SUPPLY, [day("2026-05-17", 312e9), day("2027-06-01")]) == "not_there_yet"


def test_exactly_on_the_line_is_not_past_it():
    assert state(SUPPLY, [day("2027-06-01", 310e9)]) == "not_there_yet"


@pytest.mark.parametrize(
    "today,expected",
    [("2027-12-23", "not_there_yet"), (DEADLINE, "not_there_yet"), ("2027-12-25", "looks_lost")],
)
def test_any_day_around_the_deadline(today, expected):
    last = min(today, DEADLINE)
    assert state(SUPPLY, [day(last)], today=today) == expected


def test_crossing_after_the_deadline_does_not_count():
    daily = [day(DEADLINE), day("2027-12-26", 320e9)]
    assert state(SUPPLY, daily, today="2027-12-27") == "looks_lost"


def test_no_verdict_without_data_up_to_the_deadline():
    assert state(SUPPLY, [day("2027-12-20")], today="2027-12-27") == "waiting"
    assert state(SHARE, [day("2027-12-20")], today="2027-12-27") == "waiting"


@pytest.mark.parametrize("today,expected", [(DEADLINE, "holding"), ("2027-12-25", "looks_won")])
def test_on_deadline(today, expected):
    assert state(SHARE, [day(DEADLINE)], today=today) == expected


def test_on_deadline_only_the_last_day_counts():
    daily = [day("2027-06-01"), day(DEADLINE, usdt=150e9)]
    assert state(SHARE, daily, today="2027-12-25") == "looks_lost"


def test_manual_value():
    old = paid(683e9, "2026-11-30")
    assert state(PAYMENTS, manual=[old]) == "not_there_yet"
    assert state(PAYMENTS, manual=[old], today="2027-12-05") == "waiting"
    assert state(PAYMENTS, manual=[old, paid(1e12, "2027-11-30")], today="2027-12-20") == "looks_won"
    assert state(PAYMENTS, manual=[old, paid(9e11, "2027-11-30")], today="2027-12-20") == "looks_lost"


def test_a_person_has_the_last_word():
    final = {**SUPPLY, "outcome": "lost", "resolved_on": "2027-12-28"}
    assert state(final, [day("2027-06-01", 311e9)]) == "lost"


def test_brier():
    done = [{"outcome": "won", "probability": 0.8}, {"outcome": "lost", "probability": 0.6}]
    assert brier(done) == pytest.approx((0.04 + 0.36) / 2)
    assert brier([{"outcome": "open", "probability": 0.8}]) is None


def test_log_announces_a_result_once():
    daily = [day("2027-06-01", 311e9)]
    log, first = check([SUPPLY], daily, [], date(2027, 6, 1), [])
    log, again = check([SUPPLY], daily, [], date(2027, 6, 2), log)
    assert len(first) == 1 and again == [] and len(log) == 2


def test_log_has_one_row_per_day():
    log, _ = check([SUPPLY], [day("2027-06-01")], [], date(2027, 6, 1), [])
    log, _ = check([SUPPLY], [day("2027-06-01")], [], date(2027, 6, 1), log)
    assert len(log) == 1


def test_last_per_period():
    points = [("2026-01-30", 1), ("2026-01-31", 2), ("2026-02-01", 3)]
    assert last_per_period(points, 7) == [("2026-01-31", 2), ("2026-02-01", 3)]


def test_bets_file():
    bets = load_json("bets.json")
    assert len({b["id"] for b in bets}) == len(bets)
    for b in bets:
        assert date.fromisoformat(b["made_on"]) < date.fromisoformat(b["deadline"])
        assert b["probability"] is None or 0 <= b["probability"] <= 1
        assert b["outcome"] in ("open", "won", "lost", "void")
        assert (b["outcome"] == "open") == (b["resolved_on"] is None)
        assert evaluate(b, [], load_json("manual.json"), date(2027, 1, 1)).state in STATE_LABELS


def test_charts_with_no_data_and_with_one_day():
    assert "No data yet" in charts_html([])
    assert "No data yet" in charts_html([day("2026-12-29")])
