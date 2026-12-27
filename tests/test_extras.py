from datetime import datetime

import pandas as pd
import pytest

from fivefold import explain, proofs
from fivefold.live import last_complete_day


def test_today_counts_only_in_the_evening():
    assert str(last_complete_day(datetime(2026, 12, 28, 10))) == "2026-12-27"
    assert str(last_complete_day(datetime(2026, 12, 28, 19))) == "2026-12-28"


def test_every_trade_followed_the_rules_and_a_broken_one_is_caught():
    config, data, signals, result = proofs.baseline()
    for _, trade in result.trades.iterrows():
        assert explain.broken_rules(trade, signals, data, config) == []
    cheat = result.trades.iloc[0].copy()
    cheat["entry_price"] *= 0.97
    assert explain.broken_rules(cheat, signals, data, config) == ["the buy price was not the open plus slippage"]


def test_card_numbers_fit_together():
    config, data, signals, result = proofs.baseline()
    buys = result.decisions[result.decisions["action"] == "BUY"]
    row = buys.iloc[50]
    card = explain.make_card(data, signals, result, config, pd.Timestamp(row["date"]), row["stock"])
    assert card["stop"] < card["entry"] < card["target"]
    assert card["target"] - card["entry"] == pytest.approx(2 * (card["entry"] - card["stop"]))
    assert "votes in favour" in card["why"]
