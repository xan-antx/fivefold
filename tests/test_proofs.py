"""The leak test must be able to catch a cheat, or passing it would mean nothing."""
import numpy as np
import pandas as pd
import pytest

from fivefold import factors, proofs


def test_no_leak_on_one_date():
    row = proofs.leak_check_one_day((pd.Timestamp("2019-05-23"), 1))
    assert row["cut"] == [] and row["scrambled"] == []


def test_leak_test_catches_a_planted_leak(monkeypatch):
    def cheating_strength(data, settings):
        tomorrow = data.close.shift(-1) / data.close - 1  # looks one day ahead on purpose
        return factors.Factor("Cheat", factors.make_votes(tomorrow > 0, tomorrow < 0), tomorrow, None)

    monkeypatch.setitem(factors.ALL, "strength", cheating_strength)
    proofs.baseline.cache_clear()
    row = proofs.leak_check_one_day((pd.Timestamp("2019-05-23"), 1))
    proofs.baseline.cache_clear()
    assert "strength votes" in row["cut"] and "strength votes" in row["scrambled"]


def test_random_schedule_respects_the_limits():
    times = [5, 40, 3, 60, 10] * 20
    schedule = proofs.random_schedule(times, 250, 1900, 10, 5, np.random.default_rng(1))
    assert len(schedule) == len(times)
    held = np.zeros(2000)
    for entry, leave, _ in schedule:
        assert 250 <= entry <= leave <= 1900
        held[entry:leave + 1] += 1
    assert held.max() <= 5


@pytest.fixture(scope="module")
def base():
    return proofs.baseline()


def test_trade_log_checks_pass(base):
    config, data, _, result = base
    rows, gap = proofs.check_trade_log(data, result, config)
    assert gap < 1
    assert [row["check"] for row in rows if row["status"] != "pass"] == []


def test_following_an_unlimited_trade_matches_the_engine(base):
    """The refused-trades proof uses its own small loop. It must agree with the engine on entries."""
    config, data, signals, result = base
    trade = result.trades.iloc[0]
    last = len(data.days) - 1
    copy = proofs.follow_trade(data, signals, config, trade["stock"], data.days.get_loc(trade["signal_date"]), last)
    assert copy["entry_date"] == trade["entry_date"] and copy["entry_price"] == trade["entry_price"]
