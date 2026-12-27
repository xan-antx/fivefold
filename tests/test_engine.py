"""Each test builds a tiny market where the right answer can be worked out on paper."""
import pandas as pd
import pytest
from helpers import config_without_costs, day_range, flat_market, hand_signals, paper_config, set_bar

from fivefold.engine import buy_and_hold, equity_from_trades, run_backtest

FREE = config_without_costs()


def run(data, signals, config=FREE):
    return run_backtest(data, signals, config, *day_range(data))


def one_buy(data, day=1, stock="AAA", **options):
    """Signals with a single buy order, given after the close of `day`."""
    signals = hand_signals(data, **options)
    signals.score.loc[data.days[day], stock] = 1.0
    return signals


# Fills ---------------------------------------------------------------------------------------
def test_buy_fills_at_the_next_open():
    data = flat_market()
    set_bar(data, 2, "AAA", open=103, high=104, low=102, close=104)
    trade = run(data, one_buy(data)).trades.iloc[0]
    assert (trade["signal_date"], trade["entry_date"]) == (data.days[1], data.days[2])
    assert trade["entry_price"] == 103
    assert trade["shares"] == 1941       # 20% of 10,00,000 / 103
    assert trade["first_stop"] == 99     # 103 - 2 x 2


def test_sell_signal_fills_at_the_next_open():
    data = flat_market()
    signals = one_buy(data)
    signals.score.iloc[5] = -0.2
    set_bar(data, 6, "AAA", open=98, high=99, low=97, close=98)
    trade = run(data, signals).trades.iloc[0]
    assert (trade["exit_date"], trade["exit_price"], trade["exit_reason"]) == (data.days[6], 98, "sell signal")


def test_first_order_can_come_from_the_close_before_the_period():
    data = flat_market()
    assert run(data, one_buy(data, day=0)).trades.iloc[0]["entry_date"] == data.days[1]


# Stops ---------------------------------------------------------------------------------------
def test_stop_fills_at_the_stop_price():
    data = flat_market()
    set_bar(data, 4, "AAA", open=99, high=99, low=95, close=97)
    trade = run(data, one_buy(data)).trades.iloc[0]
    assert (trade["exit_date"], trade["exit_price"], trade["exit_reason"]) == (data.days[4], 96, "stop")


def test_gap_below_the_stop_fills_at_the_open():
    data = flat_market()
    set_bar(data, 4, "AAA", open=90, high=92, low=89, close=91)
    trade = run(data, one_buy(data)).trades.iloc[0]
    assert trade["exit_price"] == 90
    assert -trade["profit"] > trade["planned_loss"]


def test_stop_works_on_the_day_of_entry():
    data = flat_market()
    set_bar(data, 2, "AAA", open=100, high=100, low=96, close=99)
    assert run(data, one_buy(data)).trades.iloc[0]["exit_date"] == data.days[2]


def test_todays_close_cannot_raise_todays_stop():
    data = flat_market()
    # A big up day whose low (97) is above the old stop (96) but below the new one (120 - 4).
    set_bar(data, 3, "AAA", open=100, high=120, low=97, close=120)
    for day in range(4, 30):
        set_bar(data, day, "AAA", open=120, high=120, low=120, close=120)
    trade = run(data, one_buy(data)).trades.iloc[0]
    assert trade["exit_reason"] == "open at end"
    assert trade["last_stop"] >= 116


def test_stop_trails_up_and_never_down():
    data = flat_market()
    signals = one_buy(data)
    signals.atr.iloc[6:] = 50.0  # a jump in ATR would put the stop far lower
    set_bar(data, 10, "AAA", open=98, high=98, low=95, close=95)
    assert run(data, signals).trades.iloc[0]["exit_price"] == 96


def test_no_new_buy_for_five_sessions_after_a_stop():
    data = flat_market()
    signals = hand_signals(data)
    signals.score.iloc[1:] = 1.0
    set_bar(data, 4, "AAA", open=99, high=99, low=95, close=100)
    result = run(data, signals)
    assert result.trades.iloc[1]["entry_date"] == data.days[10]  # sessions 5 to 9 are the wait
    assert (result.refusals["reason"] == "waiting after a stop-out").sum() == 5


def test_a_wider_stop_buys_fewer_shares_for_the_same_risk():
    data = flat_market()
    trade = run(data, one_buy(data, atr=10.0), config_without_costs(stop_atr=4.0)).trades.iloc[0]
    assert trade["first_stop"] == 60       # 100 - 4 x 10
    assert trade["shares"] == 250          # 10,000 / 40
    assert trade["planned_loss"] == 10_000


# Position limits and cash --------------------------------------------------------------------
def test_at_most_five_stocks_and_best_ones_win():
    stocks = [f"S{n}" for n in range(8)]
    data = flat_market(stocks=stocks)
    signals = hand_signals(data)
    signals.score.iloc[1] = [0.4, 0.4, 0.4, 0.6, 0.8, 0.4, 0.4, 1.0]
    signals.strength.iloc[1] = [0.0, 0.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]
    result = run(data, signals)
    assert set(result.trades["stock"]) == {"S7", "S4", "S3", "S2", "S0"}
    assert result.equity["positions"].max() == 5
    assert set(result.refusals["stock"]) == {"S1", "S5", "S6"}


def test_cash_never_negative_with_real_costs():
    stocks = [f"S{n}" for n in range(8)]
    data = flat_market(days=60, stocks=stocks)
    signals = hand_signals(data)
    signals.score.iloc[1::4] = 1.0
    signals.score.iloc[3::4] = -1.0
    result = run(data, signals, paper_config())
    assert len(result.trades) > 40
    assert result.equity["cash"].min() >= 0


def test_too_expensive_share_is_a_refusal():
    data = flat_market(price=300_000.0)
    result = run(data, one_buy(data))
    assert result.trades.empty
    assert len(result.refusals) == 1


def test_costs_reduce_the_result_by_the_logged_amount():
    data = flat_market()
    signals = one_buy(data)
    signals.score.iloc[5] = -1.0
    result = run(data, signals, paper_config())
    trade = result.trades.iloc[0]
    paid = trade["entry_fees"] + trade["exit_fees"] + trade["slippage"]
    assert 1_000_000 - result.equity["equity"].iloc[-1] == pytest.approx(paid)
    # On 2 lakh: buy 200 + 30 + 6 + 20 + GST 4.68, sell 200 + 6 + 20 + GST 4.68, slippage 100 + 100
    assert paid == pytest.approx(260.68 + 230.68 + 200, abs=2)


def test_trade_log_rebuilds_the_final_equity():
    data = flat_market(days=60, stocks=("AAA", "BBB"))
    for day in range(60):
        set_bar(data, day, "AAA", 100 + day % 7, 104 + day % 7, 96 + day % 7, 101 + day % 7)
    signals = hand_signals(data)
    signals.score.iloc[1::9] = 1.0
    signals.score.iloc[5::9] = -1.0
    result = run(data, signals, paper_config())
    assert abs(equity_from_trades(result.trades, 1_000_000) - result.equity["equity"].iloc[-1]) < 1


# Account limits ------------------------------------------------------------------------------
def hold_one_big_position(data, **options):
    """One stock with 100% of the money, so account moves equal stock moves."""
    config = config_without_costs(max_weight=1.0, risk_per_trade=1.0)
    return config, one_buy(data, **options)


def set_price_from(data, day, price, stock="AAA"):
    for d in range(day, len(data.days)):
        set_bar(data, d, stock, price, price, price, price)


def test_month_target_tightens_stops():
    data = flat_market(days=20)          # 1 to 28 January 2020
    set_price_from(data, 4, 102)         # +2% for the month
    config, signals = hold_one_big_position(data)
    result = run(data, signals, config)
    assert list(result.events["event"]) == ["month target hit"]
    assert result.trades.iloc[0]["last_stop"] == 100  # 102 - 1 x ATR, not 98


def test_stops_loosen_again_next_month_but_never_fall():
    data = flat_market(days=40)
    set_price_from(data, 4, 102)
    config, signals = hold_one_big_position(data)
    for d in range(25, 40):              # February: a higher close uses 2 x ATR again
        set_bar(data, d, "AAA", 103, 103, 103, 103)
    assert run(data, signals, config).trades.iloc[0]["last_stop"] == 100


def test_first_open_of_a_new_month_uses_the_normal_stop():
    data = flat_market(days=40, stocks=("AAA", "BBB"))
    set_price_from(data, 4, 110)         # January target hit
    config = config_without_costs()
    signals = one_buy(data)
    signals.score.loc[pd.Timestamp("2020-01-31"), "BBB"] = 1.0
    trades = run(data, signals, config).trades.set_index("stock")
    assert trades.at["BBB", "entry_date"] == pd.Timestamp("2020-02-03")
    assert trades.at["BBB", "first_stop"] == 96  # 100 - 2 x ATR, not 98


def test_month_loss_limit_blocks_buys_until_next_month():
    data = flat_market(days=40, stocks=("AAA", "BBB"))
    set_price_from(data, 4, 95)          # -5% for the month
    config = config_without_costs(max_weight=1.0, risk_per_trade=1.0)
    signals = one_buy(data, atr=10.0)    # a wide stop, so the position stays
    signals.score.loc[data.days[5]:, "BBB"] = 1.0
    signals.score.loc[data.days[5]:, "AAA"] = -1.0
    result = run(data, signals, config)
    bought = result.trades[result.trades["stock"] == "BBB"].iloc[0]
    assert "month loss limit hit" in set(result.events["event"])
    assert bought["signal_date"] == pd.Timestamp("2020-02-03")
    assert set(result.refusals["reason"]) == {"monthly loss limit was hit"}


def test_twelve_percent_fall_sells_everything_and_pauses():
    data = flat_market(days=30)
    set_price_from(data, 4, 88)          # exactly -12%
    config, signals = hold_one_big_position(data, atr=10.0)
    signals.score.iloc[6:] = 1.0
    result = run(data, signals, config)
    trade = result.trades.iloc[0]
    assert (trade["exit_date"], trade["exit_reason"]) == (data.days[5], "account pause")
    assert len(result.trades) == 1       # the Nifty never recovers, so nothing more is bought


def test_eleven_percent_fall_does_not_pause():
    data = flat_market(days=30)
    set_price_from(data, 4, 88.5)
    config, signals = hold_one_big_position(data, atr=10.0)
    assert "paused" not in set(run(data, signals, config).events["event"])


def test_resume_needs_twenty_good_sessions_after_the_pause():
    data = flat_market(days=60)
    set_price_from(data, 4, 88)
    config, signals = hold_one_big_position(data, atr=10.0, nifty_streak=500)
    signals.score.iloc[6:] = 1.0
    result = run(data, signals, config)
    assert list(result.events["event"]) == ["month loss limit hit", "paused", "resumed"]
    assert result.events["date"].iloc[-1] == data.days[24]        # 20 sessions after day 4
    assert result.trades.iloc[1]["entry_date"] == data.days[25]
    # Still 12% below the old peak, but the limit restarted, so there is no second pause.
    assert result.equity["equity"].iloc[-1] == pytest.approx(880_000, rel=1e-3)


# Comparison ----------------------------------------------------------------------------------
def test_buy_and_hold_by_hand():
    data = flat_market(stocks=("AAA", "BBB"))
    set_price_from(data, 10, 110)
    # 5,000 shares of each stock; only AAA rises by 10 rupees
    equity = buy_and_hold(data, FREE, *day_range(data))
    assert equity.iloc[-1] == 1_050_000
