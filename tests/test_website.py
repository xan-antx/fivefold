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
    assert status == 200 and [step["name"] for step in made["steps"]] == [f"{name} agent" for name in ("Trend", "Dip", "Strength", "Delivery", "Volatility")]
    share = (made["start"] + sum(step["add"] for step in made["steps"])) * (made["half"] if made["halved"] else 1)
    assert share == pytest.approx(made["share"]) and made["shares"] == int(500_000 * share / 100 / order["price"] + 1e-9)
    if order["action"] == "BUY":
        most = int(5_000 / (order["price"] - order["stop"]))  # 1% of the capital
        assert order["shares"] == min(made["shares"], most)


def test_a_reached_safety_limit_stops_every_buy():
    """The loss comes from shares already sold, so it must still count."""
    query = "money=100000&hold=SBIN:8:1050:2026-12-10&booked=2026-11:-13000"
    day = ask(f"/api/today?{query}")[1]
    assert day["limits"]["stop_buying"] and not any(order["action"] == "BUY" for order in day["orders"])
    made = ask(f"/api/developer?symbol=SBIN&{query}")[1]["agents"]
    assert made["halved"] and made["safety"]
    assert ask("/api/today?booked=nonsense")[0] == 400 and ask("/api/today?booked=2026-11:nan")[0] == 400


def test_the_backtest_and_the_unseen_test_match_their_files():
    page = ask("/api/developer?symbol=TCS")[1]["all"]
    value = 1_000_000
    for period in ("2010-2015", "2016-2023", "2024-2026"):
        value *= 1 + json.loads((ROOT / "results" / "final" / period / "metrics.json").read_text(encoding="utf-8"))["comparisons"]["strategy"]["without_interest"]["total_return"]
    assert page["final"]["strategy"] == pytest.approx(value, abs=1) and page["value"]["strategy"][-1] == page["final"]["strategy"]
    saved = json.loads((ROOT / "results" / "final" / "unseen" / "metrics.json").read_text(encoding="utf-8"))
    assert page["unseen"]["strategy"]["total_return"] == saved["comparisons"]["strategy"]["without_interest"]["total_return"] and page["unseen"]["checks"] == saved["checks"]
    assert len(page["added"]) == 5 and not set(page["unseen"]["stocks"]) & set(NAMES)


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
    assert len(page["periods"]) == 3 and "buy_and_hold" in page["unseen"] and all({"strategy", "buy_and_hold", "nifty"} <= set(row) for row in page["periods"])


@pytest.mark.parametrize("address", ["/api/stock?symbol=XX", "/api/stock", "/api/today?money=abc", "/api/today?money=5", "/api/today?hold=SBIN:-3:100",
                                     "/api/today?hold=TESLA:3:100", "/api/lab?off=magic", "/api/lab?start=50", "/api/lab?distance=nan", "/api/lab?distance=far", "/api/today?hold=SBIN", "/api/today?money=nan"])
def test_bad_requests_get_a_clear_answer(address):
    status, body = ask(address)
    assert status == 400 and body["error"].endswith(".")


# Factor Lab ------------------------------------------------------------------------------------------
def saved_cases():
    rows = json.loads((ROOT / "results" / "final" / "proofs.json").read_text(encoding="utf-8"))["cases"]
    return {row["case"]: row for row in rows if row["period"] == "2016-2023"}


def test_the_lab_starts_with_the_real_rules():
    page = ask("/api/lab")[1]
    saved = json.loads((ROOT / "results" / "final" / "2016-2023" / "metrics.json").read_text(encoding="utf-8"))
    ours, held = (saved["comparisons"][name]["without_interest"] for name in ("strategy", "buy_and_hold"))
    assert not page["changed"] and page["real"] == page["tried"]
    assert (page["real"]["return"], page["real"]["fall"], page["real"]["orders"]) == pytest.approx((ours["total_return"], ours["max_drawdown"], saved["fills"]))
    assert (page["keeping"]["return"], page["keeping"]["fall"]) == pytest.approx((held["total_return"], held["max_drawdown"]))
    assert page["value"]["real"][-1] == round(ours["final_equity"])


@pytest.mark.parametrize("switch, case", [("trend", "without trend"), ("dip", "without dip"), ("strength", "without strength"), ("delivery", "without delivery"),
                                          ("volatility", "without volatility"), ("stop", "no stop loss"), ("overall", "no overall safety limit")])
def test_every_switch_gives_the_result_of_the_saved_factor_test(switch, case):
    page = ask(f"/api/lab?off={switch}")[1]
    assert page["changed"] and (page["tried"]["return"], page["tried"]["fall"]) == pytest.approx((saved_cases()[case]["total_return"], saved_cases()[case]["max_drawdown"]))


def test_the_lab_never_uses_a_price_after_2023_and_changes_no_order():
    from fivefold.lab import STUDY, prepared
    before = ask("/api/today?money=500000")[1]["orders"]
    page = ask("/api/lab?off=trend,stop&start=7.5&distance=3")[1]
    assert prepared(STUDY)[1].days[-1].year == 2023 and page["dates"][-1] < "2024" and len(page["dates"]) == len(page["value"]["tried"])
    assert ask("/api/lab")[1]["real"] == ask("/api/lab")[1]["tried"] and ask("/api/today?money=500000")[1]["orders"] == before


def test_only_the_site_files_can_be_opened():
    for address in ("/../run.py", "/../server.py", "/%2e%2e/server.py", "/secret.txt"):
        assert server.answer(address)[0] == 404
    assert server.answer("/")[0] == 200 and server.answer("/favicon.svg")[:2] == (200, "image/svg+xml")
    assert b'rel="icon"' in server.answer("/")[2]  # without it, every visit asks for a file that does not exist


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


def test_the_pages_do_not_understate_the_loss():
    """Only about half is sold at the stop loss, so the shown loss may not sound like the most a person can lose."""
    script = (ROOT / "website" / "static" / "app.js").read_text(encoding="utf-8")
    assert "You could lose" not in script and "Lost if all" not in script
    assert "Loss if it falls to the stop loss" in script and "Loss if all fall to the stop loss" in script and "can still lose more" in script
    for order in ask("/api/today?money=100000")[1]["orders"]:
        if "could_lose" in order:
            kept = order["shares_after"] - order["sell_at_stop"]
            assert f"sell {order['sell_at_stop']} of {order['shares_after']} shares. The other {kept} can" in order["after_stop"] or not kept
