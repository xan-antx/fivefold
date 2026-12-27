from datetime import datetime

import pandas as pd
import pytest

from fivefold import explain, proofs, telegram
from fivefold.live import last_complete_day


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any attempt to send a real message fails the test."""
    def forbidden(*args, **kwargs):
        raise AssertionError("a test tried to use the network")
    monkeypatch.setattr(telegram.requests, "post", forbidden)


def test_telegram_is_off_by_default(monkeypatch):
    monkeypatch.delenv("FIVEFOLD_TELEGRAM", raising=False)
    assert telegram.offer_to_send("hello") == "off"


def test_dry_run_sends_nothing(monkeypatch, capsys):
    monkeypatch.setenv("FIVEFOLD_TELEGRAM", "dry-run")
    assert telegram.offer_to_send("hello") == "dry-run"
    assert "Nothing was sent" in capsys.readouterr().out


def test_long_text_is_split_between_cards():
    text = "\n\n".join(["x" * 1500] * 5)
    parts = telegram.split_message(text)
    assert len(parts) == 3 and all(len(part) <= telegram.LIMIT for part in parts)
    assert "\n\n".join(parts) == text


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
