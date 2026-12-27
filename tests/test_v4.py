"""V4 on tiny markets that can be worked out on paper."""
import pandas as pd
import pytest
from helpers import NO_COSTS, flat_market, set_bar

from fivefold import v4
from fivefold.config import changed, load_config

CONFIG = load_config(v4.FROZEN_V4)
FREE = changed(CONFIG, "costs", **NO_COSTS)
RULES = CONFIG["places"]


def quiet(data, atr=2.0):
    """Signals that ask for nothing special. Decisions on Fridays."""
    table = pd.DataFrame(0, index=data.days, columns=data.close.columns)
    return v4.V4Signals(delivery=table.copy(), dip=table.astype(bool), fear_high=pd.Series(False, data.days),
                        atr=table + atr, decide=pd.Series(data.days.day_of_week == 4, data.days), factors={})


def run(data, signals, config=FREE):
    return v4.run_v4(data, signals, config, data.days[1], data.days[-1])


@pytest.mark.parametrize("dip, delivery, fear, broken, expected", [
    (False, 0, False, False, 0.09), (True, 0, False, False, 0.11), (False, 1, False, False, 0.11),
    (False, -1, False, False, 0.07), (False, 0, True, False, 0.10), (True, 0, True, False, 0.12),
    (True, 0, True, True, 0.06), (False, 0, False, True, 0.045)])
def test_size_of_a_place(dip, delivery, fear, broken, expected):
    assert v4.place(dip, delivery, fear, broken, RULES) == pytest.approx(expected)


def test_everything_is_bought_at_the_first_open():
    data = flat_market(stocks=("AAA", "BBB"))
    fills = run(data, quiet(data)).fills
    assert fills[["date", "stock", "shares"]].values.tolist() == [[data.days[1], "AAA", 900], [data.days[1], "BBB", 900]]


def test_half_is_sold_at_the_level_and_the_rest_stays():
    data = flat_market(days=30)
    for day in range(4, 30):
        set_bar(data, day, "AAA", *((99, 99, 91, 91) if day == 4 else (91, 91, 91, 91)))
    result = run(data, quiet(data))  # level = 100 - 4 x 2 = 92
    sale = result.fills.iloc[1]
    assert (sale["date"], sale["shares"], sale["price"]) == (data.days[4], 450, 92)
    assert len(result.fills) == 2 and result.holdings["AAA"].shares == 450 and result.holdings["AAA"].broken


def test_an_opening_below_the_level_fills_at_the_open():
    data = flat_market(days=10)
    set_bar(data, 4, "AAA", 80, 81, 79, 80)
    assert run(data, quiet(data)).fills.iloc[1]["price"] == 80


def test_buy_back_after_recovery_in_steps_of_two_points():
    data = flat_market(days=30)                      # 1 January 2020 is a Wednesday
    set_bar(data, 4, "AAA", 99, 99, 91, 91)          # Tuesday: level 92 breaks
    fills = run(data, quiet(data)).fills             # Friday closes at 100, above 92, so it has recovered
    buys = fills[fills["side"] == "buy"].iloc[1:]
    assert list(buys["date"]) == [pd.Timestamp("2020-01-13"), pd.Timestamp("2020-01-20")]
    assert buys["shares"].iloc[0] == pytest.approx(200, abs=2)  # 2% of about 10 lakh at 100
    assert buys["shares"].iloc[1] == pytest.approx(200, abs=2)  # the last half point is too small to trade


def test_no_trade_when_the_place_is_nearly_right():
    data = flat_market(days=30)
    for day in range(3, 30):
        set_bar(data, day, "AAA", 108, 108, 108, 108)  # 9% grows to about 9.6%
    assert len(run(data, quiet(data)).fills) == 1


def test_dip_adds_two_points_at_the_next_open():
    data = flat_market(days=12)
    signals = quiet(data)
    signals.dip.loc["2020-01-10"] = True  # a Friday
    second = run(data, signals).fills.iloc[1]
    assert (second["date"], second["side"], second["shares"]) == (pd.Timestamp("2020-01-13"), "buy", 200)


def test_cash_goes_first_to_delivery_votes_and_never_below_zero():
    stocks = [f"S{n}" for n in range(10)]
    data = flat_market(days=15, stocks=stocks)
    signals = quiet(data)
    signals.dip.loc["2020-01-10"] = True            # all ten want 2 more points, but only 10% cash is left
    signals.delivery.loc["2020-01-10", "S9"] = 1    # S9 is last in the alphabet but has the Delivery vote
    result = run(data, signals, CONFIG)
    monday = result.fills[result.fills["date"] == "2020-01-13"]
    assert monday["stock"].iloc[0] == "S9" and len(monday) < 10
    assert result.equity["cash"].min() >= 0


def test_equity_can_be_rebuilt_from_the_fills_every_day():
    data = flat_market(days=60, stocks=("AAA", "BBB"))
    for day in range(60):
        set_bar(data, day, "AAA", 100 + day % 9, 106 + day % 9, 90 + day % 9, 98 + day % 9)
    result = run(data, quiet(data), CONFIG)
    assert len(result.fills) > 4
    assert (v4.equity_from_fills(result, data, 1_000_000) - result.equity["equity"]).abs().max() < 1e-6


def test_no_leak_in_v4():
    row = v4.leak_check(("2010-2015", pd.Timestamp("2013-06-19"), 3))
    assert not row["cut"] and not row["scrambled"]
