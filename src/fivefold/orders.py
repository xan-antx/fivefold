"""Turns the rules into simple orders for one person: buy, sell or hold, how many shares, stop loss and target.

The website and the Telegram bot both use this file, so they always say the same thing.
"""
from datetime import date, timedelta
from functools import lru_cache

import yaml

from .config import LIVE, RAW, ROOT, load_config
from .pipeline import load_json

XRAY = ROOT / "reports" / "xray"
SETTINGS = yaml.safe_load((ROOT / "website" / "settings.yaml").read_text(encoding="utf-8"))
NAMES = {"RELIANCE": "Reliance Industries", "HDFCBANK": "HDFC Bank", "ICICIBANK": "ICICI Bank", "SBIN": "State Bank of India",
         "INFY": "Infosys", "TCS": "Tata Consultancy Services", "ITC": "ITC", "HINDUNILVR": "Hindustan Unilever",
         "LT": "Larsen & Toubro", "BHARTIARTL": "Bharti Airtel"}
ORDER = ["SELL", "BUY", "HOLD", "WAIT"]


def rupees(value, digits=0):
    """Indian commas: 12,34,567."""
    sign, text = "-" if round(value, digits) < 0 else "", f"{abs(value):.{digits}f}"
    whole, _, part = text.partition(".")
    head, tail = whole[:-3], whole[-3:]
    while head:
        head, tail = head[:-2], f"{head[-2:]},{tail}"
    return f"{sign}₹{tail}{'.' + part if part else ''}"


def data_folder(until):
    """Fresh prices when we have them, otherwise the saved ones."""
    manifest = load_json(LIVE / "manifest.json")
    return LIVE if manifest and manifest["end"] >= until else RAW


@lru_cache(maxsize=2)
def past_tries(made_at):
    """How often the target came before the stop loss. `made_at` only makes sure that new data is counted again."""
    from .v4 import FROZEN_V4
    from .xray import target_or_stop
    index = load_json(XRAY / "index.json")
    whole = {row["stock"]: (row["close"] - row["what_proves_it_wrong"]) / row["usual_daily_move"]
             for row in index["stocks"] if not row["level_broken"]}
    return target_or_stop(data_folder(index["uses_data_until"]), index["uses_data_until"], load_config(FROZEN_V4), whole,
                          SETTINGS["target_times_risk"])


def one_order(row, money, held, bought_at, past, until="2000-01-01"):
    """What one person should do with one stock. `held` is the number of shares they own now.

    `hold_till` is the date by which the target or the stop loss was usually reached in the past. It is a guide:
    the rules never sell only because time has passed.
    """
    price, stop, stopped = row["close"], row["what_proves_it_wrong"], row["level_broken"]
    share = row["place_if_whole"] / 2 if stopped else row["place_if_whole"]
    wanted, enough = int(money * share / price), money * SETTINGS["smallest_order"]
    order = {"stock": row["stock"], "name": NAMES[row["stock"]], "price": price, "held": held, "bought_at": bought_at, "stop": None,
             "target": None, "shares": 0, "buy_above": None, "past": None}
    if not stopped:
        order.update(stop=stop, target=round(price + SETTINGS["target_times_risk"] * (price - stop), 2), past=past)

    if stopped and not held:
        order.update(action="WAIT", buy_above=stop, why=f"It fell through its stop loss. Buy only if it ends a week above {rupees(stop, 2)}.")
    elif not held and not wanted:
        order.update(action="WAIT", why=f"One share costs {rupees(price)}, which is too much for this capital. "
                                        f"You need about {rupees(price / share)} in total.")
    elif not held:
        order.update(action="BUY", shares=wanted, why="It is above its stop loss, and you do not own it yet.")
    elif held > wanted and (held - wanted) * price >= enough and held - wanted > 0:
        reason = "It fell through its stop loss. Sell part of it to limit the loss." if stopped else "It has become too large a part of your capital."
        order.update(action="SELL", shares=held - wanted, why=reason)
    elif not stopped and (wanted - held) * price >= enough:
        order.update(action="BUY", shares=wanted - held, why="You own less than planned, and it is above its stop loss.")
    elif stopped:
        order.update(action="HOLD", buy_above=stop, why=f"Keep what you have, but do not buy more. Buy again only if it ends a week above {rupees(stop, 2)}.")
    else:
        order.update(action="HOLD", why="Nothing to do. Keep the stop loss in place.")

    if past and past["sessions"] and order["stop"]:
        quick, middle, slow = past["sessions"]
        order["hold_weeks"] = [max(1, round(quick / 5)), max(1, round(slow / 5))]
        order["hold_till"] = str(date.fromisoformat(until) + timedelta(days=round(middle * 7 / 5)))
    after = held + order["shares"] * {"BUY": 1, "SELL": -1}.get(order["action"], 0)
    order["shares_after"] = after
    order["cost"] = round(order["shares"] * price)
    if order["stop"] and after:
        order["could_lose"], order["could_make"] = round(after * (price - order["stop"])), round(after * (order["target"] - price))
        order["sell_at_stop"] = after - after // 2
    if held and bought_at:
        order["profit"], order["profit_share"] = round(held * (price - bought_at)), round(price / bought_at - 1, 4)
    return order


def todays_orders(money=None, holdings=None):
    """All ten stocks for one person. `holdings` is {stock: (shares, price paid)}."""
    money, holdings = float(money or SETTINGS["money"]), holdings or {}
    index = load_json(XRAY / "index.json")
    past = past_tries(index["made_at"])
    orders = [one_order(row, money, *holdings.get(row["stock"], (0, None)), past.get(row["stock"]), index["uses_data_until"])
              for row in index["stocks"]]
    orders.sort(key=lambda order: (ORDER.index(order["action"]), -order["cost"], order["stock"]))
    return {"until": index["uses_data_until"], "money": money, "orders": orders}


def day_text(day):
    day = date.fromisoformat(day)
    return f"{day.day} {day:%b %Y}"


# The message -----------------------------------------------------------------------------------
def order_text(order):
    """One stock as a short message, the way a person would write it."""
    act, name = order["action"], order["name"]
    if act == "BUY":
        lines = [f"🟢 BUY {name}", f"{order['shares']} shares at about {rupees(order['price'], 2)}"]
    elif act == "SELL":
        lines = [f"🔴 SELL {name}", f"{order['shares']} of your {order['held']} shares at about {rupees(order['price'], 2)}", order["why"]]
    elif act == "HOLD":
        lines = [f"⚪ HOLD {name}", f"You have {order['held']} shares. Price {rupees(order['price'], 2)}"]
    else:
        lines = [f"⏳ WAIT {name}", order["why"]]
    if "profit" in order:
        lines.append(f"Your {'profit' if order['profit'] >= 0 else 'loss'} so far: {rupees(abs(order['profit']))}")
    if order["stop"] and act != "WAIT":
        lines += [f"Stop loss {rupees(order['stop'], 2)}", f"Target {rupees(order['target'], 2)}"]
        if order.get("could_lose") is not None:
            lines.append(f"You could lose {rupees(order['could_lose'])} or make {rupees(order['could_make'])}")
        if "hold_till" in order:
            lines.append(f"Hold till about {day_text(order['hold_till'])}, or until the stop loss or target is reached")
    return "\n".join(lines)


def daily_message(money=None, holdings=None):
    """The whole day in one message. Stocks to wait for are kept to one line."""
    day = todays_orders(money, holdings)
    act = [order for order in day["orders"] if order["action"] in ("BUY", "SELL")]
    hold = [order for order in day["orders"] if order["action"] == "HOLD"]
    wait = [order["name"] for order in day["orders"] if order["action"] == "WAIT"]
    closed = date.fromisoformat(day["until"])
    parts = [f"Fivefold: orders for the next market day\nPrices of {closed.day} {closed:%B %Y}. Total capital: {rupees(day['money'])}"]
    parts += [order_text(order) for order in act] or ["Nothing to buy or sell today."]
    parts += [order_text(order) for order in hold]
    if wait:
        parts.append("⏳ Wait: " + ", ".join(wait))
    return "\n\n".join(parts + ["A student project for practice. Not investment advice. You can lose money."])
