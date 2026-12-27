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
    assert status == 200 and len({len(page[name]) for name in ("days", "open", "high", "low", "close", "volume", "ema20", "ema50")}) == 1
    assert all(low <= close <= high for low, close, high in zip(page["low"], page["close"], page["high"]))


@pytest.mark.parametrize("code", NAMES)
def test_the_five_agents_add_up_to_the_order(code):
    status, page = ask(f"/api/developer?symbol={code}&money=500000")
    made, order = page["agents"], next(o for o in ask("/api/today?money=500000")[1]["orders"] if o["stock"] == code)
    assert status == 200 and len(made["steps"]) == 5
    share = sum(step.get("add", 0) for step in made["steps"]) * made["steps"][-1]["times"]
    assert share == pytest.approx(made["share"]) and made["shares"] == int(500_000 * share / 100 / order["price"] + 1e-9)
    if order["action"] == "BUY":
        assert order["shares"] == made["shares"]


def test_the_backtest_matches_the_report_files():
    page = ask("/api/developer?symbol=TCS")[1]["all"]
    joined = json.loads((ROOT / "reports" / "v4_summary.json").read_text(encoding="utf-8"))["value_of_10_lakh_from_2010_to_2026"]
    assert page["final"]["strategy"] == pytest.approx(joined["V4"], abs=1) and page["value"]["strategy"][-1] == page["final"]["strategy"]
    assert page["final"]["nifty"] == pytest.approx(joined["Nifty 50"], abs=1) and page["dates"][-1] == "2026-12-24"


@pytest.mark.parametrize("code", NAMES)
def test_reasons_show_both_sides(code):
    page = ask(f"/api/stock?symbol={code}")[1]
    assert page["good"] and page["watch"] and all(row["title"] and row["text"].endswith(".") for row in page["good"] + page["watch"])


def test_hold_till_is_after_today_and_comes_from_past_tries():
    for order in ask("/api/today")[1]["orders"]:
        if order["stop"]:
            assert order["hold_till"] > "2026-12-24" and order["hold_weeks"][0] <= order["hold_weeks"][1] and order["past"]["tries"] > 500


def test_an_unexpected_problem_gives_a_clear_answer(monkeypatch):
    monkeypatch.setitem(server.ROUTES, "/api/today", lambda query: 1 / 0)
    status, body = ask("/api/today")
    assert status == 500 and body["error"].endswith("again.")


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
    for word in (r"\bV[1-3]\b", r"[Pp]anic", r"[Rr]isk level", r"(?<!font-)\b[Ww]eight\b", r"VIX", r"guarantee", r"sure profit"):
        assert not re.search(word, text), word
    assert "Not investment advice" in text


def brightness(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


@pytest.mark.parametrize("theme", [0, 1])
def test_text_is_easy_to_read_in_light_and_dark(theme):
    """Every theme has every colour, and text stands out from its background at least 4.5 to 1."""
    blocks = re.findall(r":root(?:\[[^]]*\])? \{(.*?)\}", (STATIC / "style.css").read_text(encoding="utf-8"), re.S)
    themes = [dict(re.findall(r"--([\w-]+): (#[0-9a-fA-F]+);", block)) for block in blocks]
    assert len(themes) == 2 and set(themes[0]) == set(themes[1])
    colors = {name: value if len(value) == 7 else "#" + "".join(c * 2 for c in value[1:]) for name, value in themes[theme].items()}
    for text, back in [("ink", "bg"), ("soft", "bg"), ("soft", "side"), ("up", "bg"), ("down", "bg"), ("up", "up-bg"), ("down", "down-bg"), ("wait", "wait-bg"),
                       ("soft", "up-bg"), ("soft", "wait-bg"), ("hold", "hold-bg"), ("bg", "up"), ("bg", "down"), ("bg", "ink"), ("ink", "bubble"), ("ink", "bubble-me")]:
        light, dark = sorted((brightness(colors[text]), brightness(colors[back])), reverse=True)
        assert (light + 0.05) / (dark + 0.05) >= 4.5, (text, back)
