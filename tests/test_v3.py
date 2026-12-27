import pandas as pd
import pytest
from helpers import flat_market

from fivefold import explain, factors, proofs, v3
from fivefold.config import ROOT, load_config
from fivefold.data import load_dataset
from fivefold.decision import build_signals
from fivefold.engine import run_backtest
from fivefold.robust import weekday_decisions


# price, EMA50, EMA200 -> steady vote. Volume and RSI point the other way on purpose.
@pytest.mark.parametrize("close, fast, slow, expected", [(110, 105, 100, 1), (100, 105, 100, 0), (110, 100, 100, 0),
                                                         (90, 95, 100, -1), (90, 105, 100, 0)])
def test_steady_trend_ignores_volume_and_rsi(monkeypatch, close, fast, slow, expected):
    data = flat_market(days=3, price=close)
    table = lambda value: data.close * 0 + value
    monkeypatch.setattr(factors.ind, "ema", lambda prices, days: table(slow if days == 200 else fast))
    monkeypatch.setattr(factors.ind, "volume_balance", lambda *args: table(-0.5 if expected > 0 else 0.5))
    monkeypatch.setattr(factors.ind, "rsi", lambda *args: table(90))
    factor = factors.trend(data, {**load_config()["factors"]["trend"], "steady": True})
    assert factor.vote.iloc[-1, 0] == expected
    assert factor.reason(data.days[-1], "AAA").endswith(".")


def test_weekday_decisions_move_back_over_a_holiday():
    days = pd.DatetimeIndex(["2020-01-06", "2020-01-07", "2020-01-09", "2020-01-10", "2020-01-13"])  # no Wednesday
    assert weekday_decisions(days, 2).tolist() == [False, True, False, False, True]
    assert weekday_decisions(days, 4).tolist() == [False, False, False, True, True]


def test_choice_needs_all_eight_wins():
    good = {label: 1.0 for label in v3.MEASURES}
    better = {label: 2.0 for label in v3.MEASURES}
    rows = {"V2": {p: dict(good) for p in v3.PERIODS}, "S1": {p: dict(better) for p in v3.PERIODS}}
    assert v3.choose(rows)["accepted"]
    rows["S1"]["validation"]["worst weekday's return"] = 1.0  # equal is not better
    assert not v3.choose(rows)["accepted"]


def test_candidates_change_one_thing_at_a_time():
    c = v3.candidates()
    assert c["S1"]["risk"]["tight_stop_atr"] == 4 and c["S1"]["risk"]["max_positions"] == 5
    assert c["S2"]["risk"]["max_positions"] == 10 and "steady" not in c["S2"]["factors"]["trend"]
    assert c["S3"]["factors"]["trend"]["steady"] and "strength" in c["S3"]["factors"]["active"]
    assert "strength" not in c["S4"]["factors"]["active"]
    assert all(x["risk"]["risk_per_trade"] == 0.01 and x["risk"]["drawdown_limit"] == 0.12 for x in c.values())


def test_frozen_v3_is_candidate_s4():
    expected = v3.candidates()["S4"]
    expected.pop("fresh_universe")
    assert load_config(ROOT / "config_v3_frozen.yaml") == expected


def test_v3_has_no_leak_and_follows_its_rules():
    for day in ("2019-05-22", "2019-05-24"):
        row = proofs.leak_check_one_day((pd.Timestamp(day), 1, "v3", "original", "proofs"))
        assert row["cut"] == [] and row["scrambled"] == []
    config, data, signals, result = proofs.baseline("v3", "original", "proofs")
    assert all(explain.broken_rules(t, signals, data, config) == [] for _, t in result.trades.iterrows())


def test_a_new_account_with_no_history_still_gets_cards():
    """The first forward prediction is made before the account has lived a single day."""
    config = load_config(ROOT / "config_v3_frozen.yaml")
    data = load_dataset("2019-12-27")
    signals = build_signals(data, config)
    result = run_backtest(data, signals, config, "2019-12-30", "2019-12-27")
    cards = [explain.make_card(data, signals, result, config, data.days[-1], stock) for stock in config["universe"]]
    assert result.equity.empty and {card["action"] for card in cards} <= {"BUY", "STAY OUT"}
    assert any(card["action"] == "BUY" for card in cards)
