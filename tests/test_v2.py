"""V2 rules with hand-worked numbers, and a check that V1 still gives exactly its old results."""
import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from helpers import config_without_costs, day_range, flat_market, hand_signals, set_bar

from fivefold import explain, interest, proofs, v2
from fivefold.config import RESULTS, ROOT, load_config
from fivefold.decision import size_from_market, wants_buy, wants_sell, week_end_days
from fivefold.engine import run_backtest
from fivefold.factors import Factor
from fivefold.pipeline import run_period

JOBS = {"separate_jobs": True, "min_own_votes": 1, "sell_own_votes": -1, "sizes": [1.0, 0.5, 0.0]}


def test_v1_config_is_untouched():
    digest = hashlib.sha256((ROOT / "config_frozen.yaml").read_bytes()).hexdigest()
    assert digest == (ROOT / "config_frozen.sha256").read_text().strip()


@pytest.mark.parametrize("period", ["development", "validation"])
def test_v1_still_gives_its_old_results(period):
    config = load_config(ROOT / "config_frozen.yaml")
    run = run_period(config, *config["periods"][period])
    saved = json.loads((RESULTS / period / "metrics.json").read_text(encoding="utf-8"))
    assert run.metrics["strategy"] == saved["strategy"]
    assert run.metrics["buy_and_hold"] == saved["buy_and_hold"]


# A. Weekly decisions ---------------------------------------------------------------------------
def test_last_session_of_the_week():
    days = pd.DatetimeIndex(["2019-10-25", "2019-10-27", "2026-12-23", "2026-12-24", "2026-12-31", "2027-01-01"])
    # A Sunday session counts, a holiday Friday moves the decision to Thursday, later weeks use Friday
    assert week_end_days(days).tolist() == [False, True, False, True, False, True]


def weekly(data, **options):
    signals = hand_signals(data, **options)
    signals.decide = pd.Series(data.days.day_of_week == 4, index=data.days)
    return signals


def test_weekly_orders_wait_for_the_last_close_of_the_week():
    data = flat_market(days=30)  # starts on Wednesday 1 January 2020
    signals = weekly(data)
    signals.score.iloc[1:] = 1.0
    signals.score.loc["2020-01-14":] = -1.0  # Tuesday: the sale must wait until Friday the 17th
    trade = run_backtest(data, signals, config_without_costs(), *day_range(data)).trades.iloc[0]
    assert (trade["signal_date"], trade["entry_date"]) == (pd.Timestamp("2020-01-03"), pd.Timestamp("2020-01-06"))
    assert trade["exit_date"] == pd.Timestamp("2020-01-20")


def test_stops_stay_daily_in_a_weekly_plan():
    data = flat_market(days=30)
    signals = weekly(data)
    signals.score.iloc[2] = 1.0
    set_bar(data, 5, "AAA", open=99, high=99, low=90, close=97)  # Wednesday
    trade = run_backtest(data, signals, config_without_costs(), *day_range(data)).trades.iloc[0]
    assert (trade["exit_date"], trade["exit_price"]) == (data.days[5], 96)


def test_the_large_loss_pause_stays_daily():
    data = flat_market(days=30)
    for day in range(5, 30):
        set_bar(data, day, "AAA", 88, 88, 88, 88)  # -12% on a Wednesday
    signals = weekly(data, atr=10.0)
    signals.score.iloc[2] = 1.0
    trade = run_backtest(data, signals, config_without_costs(max_weight=1.0, risk_per_trade=1.0), *day_range(data)).trades.iloc[0]
    assert (trade["exit_date"], trade["exit_reason"]) == (data.days[6], "account pause")


# B. Separate jobs ------------------------------------------------------------------------------
@pytest.mark.parametrize("own, buy, sell", [(3, True, False), (1, True, False), (0, False, False), (-1, False, True)])
def test_only_the_stocks_own_votes_choose(own, buy, sell):
    for score in (-1.0, 0.0, 1.0):  # the average of five no longer matters
        assert wants_buy(score, own, JOBS) == buy
        assert wants_sell(score, JOBS, own) == sell


def market_factor(name, votes, days):
    table = pd.DataFrame({"AAA": votes, "BBB": votes}, index=days)
    return Factor(name, table, table, None)


def test_market_votes_set_the_size():
    days = pd.bdate_range("2020-01-01", periods=4)
    factors = {"fear": market_factor("fear", [1, -1, 0, -1], days), "panic": market_factor("panic", [0, 1, -1, -1], days)}
    assert size_from_market(factors, ["fear", "panic"], JOBS["sizes"]).tolist() == [1.0, 0.5, 0.5, 0.0]


@pytest.mark.parametrize("size, shares", [(1.0, 2000), (0.5, 1000), (0.0, None)])
def test_buy_size_full_half_or_none(size, shares):
    data = flat_market()
    signals = hand_signals(data)
    signals.own.iloc[:] = 0
    signals.own.iloc[1] = 1
    signals.size = pd.Series(size, index=data.days)
    config = config_without_costs()
    config["decision"].update(JOBS)
    result = run_backtest(data, signals, config, *day_range(data))
    if shares is None:
        assert result.trades.empty and "both high" in result.refusals["reason"].iloc[0]
    else:
        assert result.trades.iloc[0]["shares"] == shares


# C. Interest -----------------------------------------------------------------------------------
def test_interest_by_hand():
    # Repo 4.00% from 22 May 2020, so cash earns 3.00%. Friday to Monday is 3 days, then 1 day.
    cash = pd.Series(1_000_000.0, index=pd.DatetimeIndex(["2020-06-05", "2020-06-08", "2020-06-09"]))
    first = 1_000_000 * 0.03 * 3 / 365
    assert interest.interest_pot(cash).tolist() == pytest.approx([0, first, first + (1_000_000 + first) * 0.03 / 365])


def test_a_rate_change_is_not_used_before_its_day():
    rates = interest.yearly_rate(pd.DatetimeIndex(["2020-05-21", "2020-05-22"]))
    assert rates.tolist() == pytest.approx([0.034, 0.030])


def test_one_day_late_moves_every_v2_signal():
    data = flat_market(days=10)
    signals = weekly(data)
    signals.size = pd.Series(np.arange(10.0), index=data.days)
    late = signals.one_day_late()
    assert late.decide.iloc[1:].tolist() == signals.decide.iloc[:-1].tolist()
    assert late.size.iloc[1:].tolist() == signals.size.iloc[:-1].tolist()


# The acceptance rule ---------------------------------------------------------------------------
def fake_results(**numbers):
    """numbers: version -> (development Calmar, development return, validation Calmar, validation return)"""
    return {name: {"development": {"strategy": {"calmar": n[0], "total_return": n[1]}},
                   "validation": {"strategy": {"calmar": n[2], "total_return": n[3]}}} for name, n in numbers.items()}


def test_pick_uses_development_only_and_needs_all_four_wins():
    results = fake_results(V1=(1, 1, 1, 1), A=(2, 2, 2, 2), B=(3, 3, 0.5, 2))
    results["A+B"] = results["V1"]
    decision = v2.choose(results)
    assert decision["pick"] == "B" and not decision["accepted"]  # A is not used as a second chance
    results["B"]["validation"]["strategy"]["calmar"] = 1.1
    assert v2.choose(results)["accepted"]
    results["B"]["validation"]["strategy"]["total_return"] = 1  # equal is not better
    assert not v2.choose(results)["accepted"]


# The frozen V2 config, and the leak test for V2 --------------------------------------------------
def test_frozen_v2_is_v1_plus_the_two_changes():
    frozen = load_config(ROOT / "config_v2_frozen.yaml")
    new_stocks = frozen.pop("fresh_universe")
    assert frozen == v2.version_config("A+B")
    assert len(new_stocks) == 10 and not set(new_stocks) & set(frozen["universe"])


def test_v2_has_no_leak_on_midweek_and_week_end_dates():
    for day in ("2019-05-22", "2019-05-24", "2019-10-25"):
        row = proofs.leak_check_one_day((pd.Timestamp(day), 1, "v2", "original", "proofs"))
        assert row["cut"] == [] and row["scrambled"] == []


def test_v2_trades_follow_the_v2_rules():
    config, data, signals, result = proofs.baseline("v2", "original", "proofs")
    assert [explain.broken_rules(t, signals, data, config) for _, t in result.trades.iterrows()] == [[]] * len(result.trades)
    assert result.trades["signal_date"].isin(signals.decide.index[signals.decide]).all()
