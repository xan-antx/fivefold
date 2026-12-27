"""The final rules on tiny markets that can be worked out on paper. The unseen stocks are never touched here."""
import hashlib

import pandas as pd
import pytest
from helpers import NO_COSTS, flat_market, set_bar

from fivefold import final, v4
from fivefold.config import ROOT, changed, load_config

CONFIG = load_config(final.FROZEN)
FREE = changed(CONFIG, "costs", **NO_COSTS)


def quiet(data, atr=2.0, share=0.09, streak=0):
    table = pd.DataFrame(0, index=data.days, columns=data.close.columns)
    return v4.V4Signals(delivery=table.copy(), dip=table.astype(bool), fear_high=pd.Series(False, data.days), atr=table + atr,
                        decide=pd.Series(data.days.day_of_week == 4, data.days), factors={}, share=table + share, nifty_streak=pd.Series(streak, data.days))


def run(data, signals, config=FREE):
    return v4.run_v4(data, signals, config, data.days[1], data.days[-1])


def test_the_settings_are_the_frozen_ones():
    assert hashlib.sha256(final.FROZEN.read_bytes()).hexdigest() == (ROOT / "config_final.sha256").read_text().strip()
    assert CONFIG["votes"] == final.VOTES and not set(CONFIG["universe"]) & set(CONFIG["unseen_stocks"])


def test_five_equal_votes_make_the_place():
    config, data, signals, start, _ = final.prepared("2016-2023")
    votes = final.votes_of(signals, signals.factors["strength"])
    assert list(votes) == final.VOTES
    assert all(set(table.loc[start:].to_numpy().ravel()) <= {-1, 0, 1} for table in votes.values())
    day, stock = pd.Timestamp("2020-03-13"), "RELIANCE"
    by_hand = 0.09 + 0.01 * sum(int(table.at[day, stock]) for table in votes.values())
    assert signals.share.at[day, stock] == pytest.approx(by_hand)
    assert votes["volatility"].at[day, stock] == 1  # the Covid crash
    assert signals.share.loc[start:].to_numpy().min() >= 0.06 - 1e-9 and signals.share.loc[start:].to_numpy().max() <= 0.14 + 1e-9


def test_planned_loss_of_one_trade_is_never_above_one_percent():
    # ATR 5 puts the stop 20 below 100. 1% of 10 lakh is 10,000, so at most 500 shares, not the 900 of a 9% place.
    data = flat_market(days=10)
    result = run(data, quiet(data, atr=5.0))
    assert result.fills.iloc[0]["shares"] == 500
    assert result.worst_planned_loss == pytest.approx(0.01)


def falling_market(price, days=60):
    """Ten stocks that fall together on day 5, after all of them were bought."""
    stocks = [f"S{n}" for n in range(10)]
    data = flat_market(days=days, stocks=stocks)
    for day in range(5, days):
        for stock in stocks:
            set_bar(data, day, stock, price, price, price, price)
    return data


def test_overall_limit_cuts_every_holding_to_half_and_stops_buying():
    # 90% is invested, so a fall of 14% costs the account 12.6%. The wide ATR keeps the stop losses away.
    data = falling_market(86.0)
    config = changed(FREE, "safety", loss_per_trade=1.0)
    result = run(data, quiet(data, atr=10.0), config)
    assert result.events == [(data.days[5], "safety limit hit")] and result.safe
    sales = result.fills[result.fills["date"] == data.days[6]]
    assert len(sales) == 10 and set(sales["reason"]) == {"safety limit"}
    left = 1 - result.equity["cash"].iloc[-1] / result.equity["equity"].iloc[-1]
    assert left == pytest.approx(0.45, abs=0.01)
    assert not (result.fills["side"] == "buy")[result.fills["date"] > data.days[5]].any()


def test_a_smaller_fall_does_not_start_the_safety_limit():
    data = falling_market(87.0)  # 11.7% of the account
    assert run(data, quiet(data, atr=10.0), changed(FREE, "safety", loss_per_trade=1.0)).events == []


def test_normal_trading_needs_twenty_good_sessions_after_the_limit():
    data = falling_market(86.0)
    result = run(data, quiet(data, atr=10.0, streak=500), changed(FREE, "safety", loss_per_trade=1.0))
    assert result.events == [(data.days[5], "safety limit hit"), (data.days[25], "normal trading again")]
    assert (result.fills["side"] == "buy")[result.fills["date"] > data.days[25]].any() and not result.safe


def test_never_buy_below_the_stop_loss():
    data = flat_market(days=30)
    for day in range(4, 30):
        set_bar(data, day, "AAA", *((99, 99, 91, 91) if day == 4 else (91, 91, 91, 91)))
    signals = quiet(data)
    signals.share.iloc[8:] = 0.14  # all votes turn positive while the price stays below the stop loss
    fills = run(data, signals).fills
    assert list(fills["side"]) == ["buy", "sell"]


def test_the_older_engine_still_gives_its_old_results():
    import json
    from fivefold.config import RESULTS
    saved = json.loads((RESULTS / "v4" / "2024-2026" / "metrics.json").read_text(encoding="utf-8"))
    assert v4.run_period_v4("2024-2026")[0]["comparisons"]["strategy"] == saved["comparisons"]["strategy"]


def test_no_leak_in_the_final_rules():
    row = final.leak_check(("2016-2023", pd.Timestamp("2019-05-22"), 3))
    assert not row["cut"] and not row["scrambled"]


def test_win_rate_by_hand():
    fills = pd.DataFrame([("A", "buy", 10, 100.0, 0.0), ("A", "sell", 5, 120.0, 0.0), ("A", "buy", 5, 140.0, 0.0), ("A", "sell", 5, 110.0, 0.0)],
                         columns=["stock", "side", "shares", "price", "fees"])
    assert final.win_rate(fills) == 0.5  # sold at 120 against 100, then at 110 against an average of 120
