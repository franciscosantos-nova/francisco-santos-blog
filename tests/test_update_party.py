import csv
import http.client
import io
from datetime import datetime, timedelta, timezone

import pytest

from scripts import update_party
from scripts.update_party import BadData, fetch, parse, update

START = datetime(2026, 12, 20, tzinfo=timezone.utc)
BASE = {None: 280e9, 1: 169e9, 2: 69e9, 443: 1.5e9}


def feed(days, change=None):
    """A stand-in for the API with `days` daily records from START."""
    change = change or {}

    def get(coin_id):
        records = []
        for i in range(days):
            value = change.get((coin_id, i), BASE[coin_id] + i * 1e6)
            usd = {} if value is None else {"peggedUSD": value}
            stamp = str(int((START + timedelta(days=i)).timestamp()))
            records.append({"date": stamp, "totalCirculatingUSD": usd})
        return records

    return get


def at(day):
    return START + timedelta(days=day, hours=7)


def rows(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


@pytest.fixture
def path(tmp_path):
    return tmp_path / "daily.csv"


def test_first_run_backfills(path):
    assert update(path, feed(5), at(4)) == 5
    assert [r["date"] for r in rows(path)] == [f"2026-12-{d}" for d in range(20, 25)]


def test_requests_open_usd_by_id(path):
    asked = []
    get = feed(3)
    update(path, lambda coin_id: asked.append(coin_id) or get(coin_id), at(2))
    assert asked == [None, 1, 2, 443]


def test_past_rows_never_change(path):
    update(path, feed(3), at(2))
    before = rows(path)
    revised = {(None, i): 281e9 for i in range(3)}
    update(path, feed(4, revised), at(3))
    assert rows(path)[:3] == before
    assert len(rows(path)) == 4


def test_second_run_on_a_day_replaces_only_that_day(path):
    update(path, feed(3), at(2))
    before = rows(path)
    update(path, feed(3, {(None, 2): 281e9}), at(2) + timedelta(hours=3))
    after = rows(path)
    assert after[:2] == before[:2] and len(after) == 3
    assert after[2]["supply_usd"] == "281000000000"


def test_missed_days_are_filled_in(path):
    update(path, feed(2), at(1))
    assert update(path, feed(6), at(5)) == 4
    assert len(rows(path)) == 6


@pytest.mark.parametrize(
    "change",
    [
        {(None, 3): 280e9 * 1.06},  # supply jumps 6%
        {(443, 3): None},  # a coin is missing
        {(1, 3): 0},
        {(2, 3): -1},
    ],
)
def test_bad_data_writes_nothing(path, change):
    update(path, feed(3), at(2))
    before = path.read_bytes()
    with pytest.raises(BadData):
        update(path, feed(4, change), at(3))
    assert path.read_bytes() == before


def test_accept_jump_allows_a_checked_move(path):
    update(path, feed(3), at(2))
    assert update(path, feed(4, {(None, 3): 300e9}), at(3), accept_jump=True) == 1


def test_accept_jump_still_rejects_missing_data(path):
    update(path, feed(3), at(2))
    with pytest.raises(BadData):
        update(path, feed(4, {(443, 3): None}), at(3), accept_jump=True)


def test_old_data_is_rejected(path):
    with pytest.raises(BadData, match="days old"):
        update(path, feed(3), at(6))


@pytest.mark.parametrize("payload", [[], {}, [{"date": "x"}], [{"date": "1", "totalCirculatingUSD": None}]])
def test_unexpected_payload(payload):
    with pytest.raises(BadData):
        parse(payload)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), "abc", {}])
def test_values_that_are_not_numbers_write_nothing(path, value):
    update(path, feed(3), at(2))
    before = path.read_bytes()
    with pytest.raises(BadData):
        update(path, feed(4, {(None, 3): value}), at(3))
    assert path.read_bytes() == before


def test_a_connection_cut_mid_response_is_retried(monkeypatch):
    answers = [http.client.IncompleteRead(b""), io.BytesIO(b'[{"date": "1"}]')]

    def urlopen(*args, **kwargs):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(update_party.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(update_party.time, "sleep", lambda seconds: None)
    assert fetch(1) == [{"date": "1"}]


def test_a_connection_that_is_always_cut_is_bad_data(monkeypatch):
    def urlopen(*args, **kwargs):
        raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(update_party.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(update_party.time, "sleep", lambda seconds: None)
    with pytest.raises(BadData):
        fetch(1)
