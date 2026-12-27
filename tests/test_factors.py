"""Hand-worked votes on both sides of every threshold."""
import numpy as np
import pandas as pd
import pytest
from helpers import flat_market

from fivefold import factors
from fivefold.config import load_config

SETTINGS = load_config()["factors"]


def last_vote(factor):
    return int(factor.vote.iloc[-1, 0])


# close, EMA50, EMA200, volume balance, RSI -> vote
@pytest.mark.parametrize("close, fast, slow, balance, rsi, expected", [
    (110, 105, 100, 0.1, 60, 1),
    (110, 105, 100, 0.1, 70, 1),     # exactly 70 is still allowed
    (110, 105, 100, 0.1, 70.1, 0),   # above 70 cancels the +1
    (110, 105, 100, 0.0, 60, 0),     # volume must be above zero
    (100, 105, 100, 0.1, 60, 0),     # price must be above, not equal
    (110, 100, 100, 0.1, 60, 0),
    (90, 95, 100, -0.1, 40, -1),
    (90, 95, 100, -0.1, 75, -1),     # RSI never cancels a -1
    (90, 95, 100, 0.0, 40, 0),
    (90, 105, 100, -0.1, 40, 0),
])
def test_trend_votes(monkeypatch, close, fast, slow, balance, rsi, expected):
    data = flat_market(days=3, price=close)
    table = lambda value: data.close * 0 + value
    monkeypatch.setattr(factors.ind, "ema", lambda prices, days: table(slow if days == 200 else fast))
    monkeypatch.setattr(factors.ind, "volume_balance", lambda *args: table(balance))
    monkeypatch.setattr(factors.ind, "rsi", lambda *args: table(rsi))
    assert last_vote(factors.trend(data, SETTINGS["trend"])) == expected


@pytest.mark.parametrize("stock_now, nifty_now, expected", [
    (105, 100, 0), (105.01, 100, 1), (95, 100, 0), (94.99, 100, -1),
    (120, 116, 0),    # +20% against +16% is only 4 points
    (90, 80, 1),      # it fell, but it still beat the market
])
def test_strength_votes(stock_now, nifty_now, expected):
    data = flat_market(days=127)
    data.close.iloc[-1] = stock_now
    data.nifty.iloc[-1] = nifty_now
    assert last_vote(factors.strength(data, SETTINGS["strength"])) == expected


# With 55 days at 50% and 5 days at x: ratio = x / ((55 * 50 + 5 * x) / 60)
RATIO_110 = 1.10 * 55 * 50 / (60 - 1.10 * 5)


@pytest.mark.parametrize("recent_delivery, price_now, expected", [
    (RATIO_110, 101, 1), (RATIO_110, 99, -1), (RATIO_110, 100, 0),
    (RATIO_110 - 0.01, 101, 0), (RATIO_110 - 0.01, 99, 0), (40, 101, 0),
])
def test_delivery_votes(recent_delivery, price_now, expected):
    data = flat_market(days=60)
    data.delivery.iloc[-5:] = recent_delivery
    data.close.iloc[-1] = price_now
    assert last_vote(factors.delivery(data, SETTINGS["delivery"])) == expected


@pytest.mark.parametrize("vix_today, expected", [
    (2.5, 1),    # rank 2 of 10 = 20%
    (3.5, 0),    # rank 3 of 10 = exactly 30%
    (8.5, 0),    # rank 8 of 10 = exactly 80%
    (9.5, -1),   # rank 9 of 10 = 90%
])
def test_fear_votes(vix_today, expected):
    data = flat_market(days=10)
    data.vix.iloc[:] = [2, 3, 4, 5, 6, 7, 8, 9, 10, vix_today]
    assert last_vote(factors.fear(data, {**SETTINGS["fear"], "lookback": 10})) == expected


@pytest.mark.parametrize("z, expected", [(2.0, -1), (1.99, 0), (0.01, 0), (0.0, 1), (-1.0, 1)])
def test_panic_votes_and_two_day_delay(z, expected):
    data = flat_market(days=5)
    decision_day = data.days[-1]
    visible = decision_day - pd.Timedelta(days=2)
    before = pd.date_range(end=visible - pd.Timedelta(days=1), periods=60)
    logs = np.array([6.0, 8.0] * 30)  # average 7
    data.views.loc[before] = np.expm1(logs)
    data.views.loc[visible] = np.expm1(7 + z * logs.std(ddof=1))
    data.views.loc[visible + pd.Timedelta(days=1):] = 1e9  # newer numbers must not be used
    assert last_vote(factors.panic(data, SETTINGS["panic"])) == expected


def test_missing_data_votes_zero_and_says_so():
    data = flat_market(days=300)
    data.delivery.iloc[-1] = np.nan
    data.vix.iloc[-1] = np.nan
    data.views.iloc[-3] = np.nan
    for name in ("delivery", "fear", "panic"):
        factor = factors.ALL[name](data, SETTINGS[name])
        assert last_vote(factor) == 0
        assert "missing" in factor.reason(data.days[-1], "AAA")


def test_short_history_is_missing_not_a_guess():
    data = flat_market(days=100)
    for name, factor in factors.compute_factors(data, load_config()).items():
        if name in ("trend", "strength", "fear"):
            assert (factor.vote == 0).all().all() and factor.value.isna().all().all()


def test_every_vote_has_a_sentence():
    data = flat_market(days=300)
    data.close.iloc[-1] = 101
    for factor in factors.compute_factors(data, load_config()).values():
        assert factor.reason(data.days[-1], "AAA").endswith(".")
