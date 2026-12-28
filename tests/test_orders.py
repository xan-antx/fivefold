"""The orders a person sees, and the Telegram bot with a pretend Telegram. No test uses the network."""
import json

import pytest

from fivefold import orders, telegram
from fivefold.orders import one_order, rupees

GOOD = {"stock": "SBIN", "close": 100.0, "what_proves_it_wrong": 90.0, "level_broken": False, "place_if_whole": 0.09}
FELL = {**GOOD, "what_proves_it_wrong": 110.0, "level_broken": True}


def test_indian_commas():
    assert [rupees(n) for n in (0, 999, 1000, 123456, 12345678, -4500)] == ["₹0", "₹999", "₹1,000", "₹1,23,456", "₹1,23,45,678", "-₹4,500"]
    assert rupees(1092.5, 2) == "₹1,092.50"


def test_a_buy_order_by_hand():
    # 9% of 1,00,000 is 9,000, so 90 shares at 100. Stop 10 below, target 20 above.
    order = one_order(GOOD, 100_000, 0, None, None)
    assert (order["action"], order["shares"], order["stop"], order["target"]) == ("BUY", 90, 90.0, 120.0)
    assert (order["could_lose"], order["could_make"], order["sell_at_stop"]) == (900, 1800, 45)
    assert order["after_stop"] == "You then sell 45 of 90 shares. The other 45 can still lose more."


def test_the_message_says_that_only_a_part_is_sold_at_the_stop_loss():
    assert orders.after_stop(5) == "You then sell 3 of 5 shares. The other 2 can still lose more."
    assert orders.after_stop(1) == "You then sell your only share."
    text = orders.order_text(one_order(GOOD, 100_000, 0, None, None))
    assert "Loss if it falls to the stop loss: ₹900. You then sell 45 of 90 shares. The other 45 can still lose more." in text
    assert "You could lose" not in text


@pytest.mark.parametrize("row, held, action, shares", [
    (GOOD, 90, "HOLD", 0), (GOOD, 50, "BUY", 40), (GOOD, 85, "HOLD", 0), (GOOD, 150, "SELL", 60),
    (FELL, 0, "WAIT", 0), (FELL, 90, "SELL", 45), (FELL, 45, "HOLD", 0)])
def test_what_to_do_depends_on_what_you_own(row, held, action, shares):
    order = one_order(row, 100_000, held, 95.0 if held else None, None)
    assert (order["action"], order["shares"]) == (action, shares)


def test_one_trade_never_risks_more_than_one_percent():
    # The stop is 30 below. 1% of 1,00,000 is 1,000, so at most 33 shares instead of 90.
    order = one_order({**GOOD, "what_proves_it_wrong": 70.0}, 100_000, 0, None, None)
    assert (order["shares"], order["could_lose"]) == (33, 990)


def test_safety_limit_stops_buying_and_halves_holdings():
    order = one_order(GOOD, 100_000, 0, None, None, stop_buying=True)
    assert (order["action"], order["shares"], order["why"]) == ("WAIT", 0, "Safety limit reached. Do not buy now.")
    order = one_order(GOOD, 100_000, 90, 100.0, None, stop_buying=True)
    assert (order["action"], order["shares"]) == ("SELL", 45)


def test_a_persons_own_limits_by_hand():
    index = {"uses_data_until": "2026-12-24", "safety_mode": False, "stocks": [{"stock": "SBIN", "close": 100.0, "before_this_month": 95.0}]}
    limits = orders.safety_limits(index, 100_000, {"SBIN": (100, 150.0, "2026-10-01")})
    assert (limits["profit"], limits["profit_share"], limits["month_profit"], limits["stop_buying"]) == (-5000, -0.05, 500, None)
    assert orders.safety_limits(index, 100_000, {"SBIN": (100, 98.0, "2026-12-10")})["month_profit"] == 200  # bought this month, so from the price paid
    assert orders.safety_limits(index, 100_000, {"SBIN": (100, 98.0)})["month_profit"] == 200  # no date: from the price paid
    assert "lost 12%" in orders.safety_limits(index, 100_000, {"SBIN": (240, 150.0)})["stop_buying"]
    booked = orders.safety_limits(index, 100_000, {"SBIN": (100, 98.0)}, {"2026-11": -13_000, "2026-12": 300})  # sold shares still count
    assert (booked["profit"], booked["month_profit"]) == (-12_500, 500) and "lost 12%" in booked["stop_buying"]
    assert "fallen too far together" in orders.safety_limits({**index, "safety_mode": True}, 100_000, {})["stop_buying"]


def test_profit_so_far():
    order = one_order(GOOD, 100_000, 90, 80.0, None)
    assert (order["profit"], order["profit_share"]) == (1800, 0.25)


def test_too_little_money_is_said_clearly():
    order = one_order({**GOOD, "close": 4000.0, "what_proves_it_wrong": 3800.0}, 10_000, 0, None, None)
    assert order["action"] == "WAIT" and "₹44,444" in order["why"]


def test_todays_message_has_stop_and_target_for_every_buy():
    day = orders.todays_orders(100_000)
    text = orders.daily_message(100_000)
    assert len(day["orders"]) == 10
    for order in day["orders"]:
        if order["action"] == "BUY":
            assert order["stop"] < order["price"] < order["target"] and f"Stop loss {rupees(order['stop'], 2)}" in text
    assert "Not investment advice" in text


@pytest.mark.parametrize("words, stock", [("sbi", "SBIN"), ("Reliance", "RELIANCE"), ("hdfc bank", "HDFCBANK"), ("L&T", "LT"), ("tcs", "TCS"),
                                          ("ban", None), ("tesla", None), ("", None)])
def test_finding_a_stock(words, stock):
    assert telegram.find_stock(words) == stock


class PretendTelegram:
    """Keeps what the bot would have sent."""
    ok = True

    def __init__(self, updates):
        self.updates, self.sent = updates, []

    def __call__(self, address, json, timeout):
        self.method, self.values = address.rsplit("/", 1)[1], json
        if self.method == "sendMessage":
            self.sent.append((json["chat_id"], json["text"]))
        return self

    def json(self):
        return {"result": self.updates if self.method == "getUpdates" else {}}


def message(number, text, kind="private"):
    return {"update_id": number, "message": {"text": text, "chat": {"id": 7, "type": kind}}}


@pytest.fixture
def people_file(tmp_path, monkeypatch):
    monkeypatch.setattr(telegram, "PEOPLE", tmp_path / "people.json")


def test_a_conversation(people_file):
    talk = ["start", "money 5,00,000", "bought SBI 10 1000", "SBI", "my stocks", "sold SBI", "sold SBI 11 900", "sold SBI 4 900", "sold SBI 6 1100", "tesla"]
    server = PretendTelegram([message(n, text) for n, text in enumerate(talk)])
    telegram.Bot("secret", server).listen()
    answers = [text for _, text in server.sent]
    assert "₹5,00,000" in answers[1] and "10 shares of State Bank" in answers[2]
    assert "State Bank of India" in answers[3] and "State Bank of India" in answers[4] and "shares and the price" in answers[5]
    assert "cannot take away 11" in answers[6] and "Loss: ₹400. You still own 6" in answers[7] and "Profit: ₹600. You still own 0" in answers[8]
    assert "only know ten stocks" in answers[9]
    person = json.loads(telegram.PEOPLE.read_text())["7"]
    assert person["holdings"] == {} and list(person["booked"].values()) == [200]


def test_daily_message_goes_once_a_day_and_stops_when_asked(people_file):
    from datetime import datetime
    server = PretendTelegram([message(1, "start")])
    bot = telegram.Bot("secret", server)
    bot.listen()
    bot.send_daily(datetime(2026, 12, 28, 19, 30))
    bot.send_daily(datetime(2026, 12, 28, 21, 0))
    assert sum("Fivefold: orders for the next market day" in text for _, text in server.sent) == 1
    server.updates = [message(2, "stop")]
    bot.listen()
    bot.send_daily(datetime(2026, 12, 29, 19, 30))
    assert sum("Fivefold: orders for the next market day" in text for _, text in server.sent) == 1


def test_groups_are_ignored_and_the_token_is_never_saved(people_file):
    server = PretendTelegram([message(1, "today", "group"), message(2, "start")])
    telegram.Bot("secret", server).listen()
    assert len(server.sent) == 1 and "secret" not in json.dumps(server.sent) + telegram.PEOPLE.read_text()


def test_without_a_token_nothing_is_sent(monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setattr(telegram.requests, "post", lambda *a, **k: pytest.fail("a test tried to send a message"))
    telegram.run(lambda: None)
    assert "Nothing is sent" in capsys.readouterr().out


def test_a_wrong_token_is_said_clearly(monkeypatch, capsys):
    class Refused:
        ok, status_code = False, 401
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "wrong-secret")
    monkeypatch.setattr(telegram.Bot.__init__, "__defaults__", (lambda *a, **k: Refused(),))
    telegram.run(lambda: None)
    out = capsys.readouterr().out
    assert "did not accept this token" in out and "wrong-secret" not in out


def test_long_messages_are_split_between_orders():
    text = "\n\n".join(["x" * 1500] * 5)
    parts = telegram.split_message(text)
    assert len(parts) == 3 and all(len(part) <= telegram.LIMIT for part in parts) and "\n\n".join(parts) == text
