"""The website must show the same orders as the Telegram bot, in words a normal person knows."""
import json
import re

import pytest

from fivefold.config import ROOT
from fivefold.orders import NAMES, daily_message, todays_orders
from website import server

STATIC = ROOT / "website" / "static"


def ask(address):
    def not_allowed(word):
        raise AssertionError(f"{word} is not valid JSON, a browser would refuse the page")
    status, _, body = server.answer(address)
    return status, json.loads(body, parse_constant=not_allowed)


def test_today_shows_ten_stocks_and_the_same_orders_as_the_bot():
    status, page = ask("/api/today?money=500000&hold=SBIN:60:1010,RELIANCE:40:1400")
    same = todays_orders(500_000, {"SBIN": (60, 1010.0), "RELIANCE": (40, 1400.0)})["orders"]
    assert status == 200 and [(o["stock"], o["action"], o["shares"], o["stop"], o["target"]) for o in page["orders"]] \
        == [(o["stock"], o["action"], o["shares"], o["stop"], o["target"]) for o in same]
    assert ask("/api/message?money=500000&hold=SBIN:60:1010")[1]["text"] == daily_message(500_000, {"SBIN": (60, 1010.0)})


@pytest.mark.parametrize("code", NAMES)
def test_every_chart_is_complete(code):
    status, page = ask(f"/api/stock?symbol={code}")
    assert status == 200 and len({len(page[name]) for name in ("days", "open", "high", "low", "close", "volume", "average")}) == 1
    assert all(low <= close <= high for low, close, high in zip(page["low"], page["close"], page["high"]))


def test_the_chart_ends_at_the_price_in_the_order():
    orders = {o["stock"]: o["price"] for o in ask("/api/today")[1]["orders"]}
    assert all(ask(f"/api/stock?symbol={code}")[1]["close"][-1] == pytest.approx(price, abs=0.01) for code, price in orders.items())


def test_past_results_always_come_with_holding():
    page = ask("/api/past")[1]
    assert len(page["periods"]) == 3 and all({"strategy", "buy_and_hold", "nifty"} <= set(row) for row in page["periods"])


@pytest.mark.parametrize("address", ["/api/stock?symbol=XX", "/api/stock", "/api/today?money=abc", "/api/today?money=5", "/api/today?hold=SBIN:-3:100",
                                     "/api/today?hold=TESLA:3:100", "/api/today?hold=SBIN", "/api/today?money=nan"])
def test_bad_requests_get_a_clear_answer(address):
    status, body = ask(address)
    assert status == 400 and body["error"].endswith(".")


def test_only_the_site_files_can_be_opened():
    for address in ("/../run.py", "/../server.py", "/%2e%2e/server.py", "/secret.txt"):
        assert server.answer(address)[0] == 404
    assert server.answer("/")[0] == 200


def test_plain_words_and_no_false_promises():
    text = "".join((STATIC / name).read_text(encoding="utf-8") for name in ("index.html", "app.js"))
    for word in (r"\bV[1-3]\b", r"[Pp]anic", r"[Ff]actor", r"[Rr]isk level", r"(?<!font-)\b[Ww]eight\b", r"VIX", r"guarantee", r"sure profit"):
        assert not re.search(word, text), word
    assert "Not investment advice" in text
