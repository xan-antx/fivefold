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
RULES = load_config(ROOT / "config_final.yaml")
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
    from .xray import target_or_stop
    index = load_json(XRAY / "index.json")
    whole = {row["stock"]: (row["close"] - row["what_proves_it_wrong"]) / row["usual_daily_move"]
             for row in index["stocks"] if not row["level_broken"]}
    return target_or_stop(data_folder(index["uses_data_until"]), index["uses_data_until"], RULES, whole,
                          SETTINGS["target_times_risk"])


def after_stop(shares):
    """What happens at the stop loss. Only about half is sold, so the shown loss is not the largest possible loss."""
    sell = shares - shares // 2
    if sell == shares:
        return "You then sell your only share."
    return f"You then sell {sell} of {shares} shares. The other {shares - sell} can still lose more."


def one_order(row, money, held, bought_at, past, until="2000-01-01", stop_buying=False):
    """What one person should do with one stock. `held` is the number of shares they own now.

    `hold_till` is the date by which the target or the stop loss was usually reached in the past. It is a guide:
    the rules never sell only because time has passed. `stop_buying` is true when a safety limit is hit.
    """
    half, safety = RULES["places"]["broken_share"], RULES["safety"]
    price, stop, stopped = row["close"], row["what_proves_it_wrong"], row["level_broken"]
    share = row["place_if_whole"] * (half if stopped or stop_buying else 1)
    wanted, enough = int(money * share / price), money * SETTINGS["smallest_order"]
    order = {"stock": row["stock"], "name": NAMES[row["stock"]], "price": price, "held": held, "bought_at": bought_at, "stop": None,
             "target": None, "shares": 0, "buy_above": None, "past": None}
    if not stopped:
        order.update(stop=stop, target=round(price + SETTINGS["target_times_risk"] * (price - stop), 2), past=past)

    if not stopped and wanted > held:  # one trade may never risk more than 1% of the capital
        wanted = max(held, min(wanted, int(money * safety["loss_per_trade"] / (price - stop)))) if price > stop else held

    if stop_buying and not held:
        order.update(action="WAIT", stop=None, target=None, past=None, why="Safety limit reached. Do not buy now.")
    elif stopped and not held:
        order.update(action="WAIT", buy_above=stop, why=f"It fell through its stop loss. Buy only if it ends a week above {rupees(stop, 2)}.")
    elif not held and not wanted:
        order.update(action="WAIT", why=f"One share costs {rupees(price)}, which is too much for this capital. "
                                        f"You need about {rupees(price / share)} in total.")
    elif not held:
        order.update(action="BUY", shares=wanted, why="It is above its stop loss, and you do not own it yet.")
    elif held > wanted and (held - wanted) * price >= enough and held - wanted > 0:
        reason = "It fell through its stop loss. Sell part of it to limit the loss." if stopped else "It has become too large a part of your capital."
        if stop_buying and not stopped:
            reason = "Safety limit reached. Sell down to half of the normal size."
        order.update(action="SELL", shares=held - wanted, why=reason)
    elif not stopped and not stop_buying and wanted > held and (wanted - held) * price >= enough:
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
        order["after_stop"] = after_stop(after)
    if held and bought_at:
        order["profit"], order["profit_share"] = round(held * (price - bought_at)), round(price / bought_at - 1, 4)
    return order


def safety_limits(index, money, holdings, booked=None):
    """The profit target of the month and the largest total loss of this person.

    `booked` is the profit or loss of shares already sold, by month, for example {"2026-12": -4000}.
    """
    safety, rows = RULES["safety"], {row["stock"]: row for row in index["stocks"]}
    month, booked = index["uses_data_until"][:7], booked or {}
    profit, this_month = sum(booked.values()), booked.get(month, 0.0)
    for stock, (shares, paid, *day) in holdings.items():
        price = rows[stock]["close"]
        older = bool(day and day[0] and day[0][:7] < month)  # without a date we count from the price paid
        started = rows[stock]["before_this_month"] if older else paid
        profit += shares * (price - paid)
        this_month += shares * (price - started)
    stop = None
    if profit <= -safety["overall_fall"] * money:
        stop = f"You have lost {safety['overall_fall']:.0%} or more of your capital. Each holding is cut to half of its normal size."
    elif index["safety_mode"]:
        stop = "The ten stocks have fallen too far together. Each holding is cut to half of its normal size until the market recovers."
    return {"stop_buying": stop, "profit": round(profit), "profit_share": round(profit / money, 4), "largest_loss": safety["overall_fall"],
            "largest_loss_rupees": round(money * safety["overall_fall"]), "month_profit": round(this_month), "month_target": safety["month_target"],
            "month_target_rupees": round(money * safety["month_target"]), "loss_per_trade": safety["loss_per_trade"]}


def todays_orders(money=None, holdings=None, booked=None):
    """All ten stocks for one person. `holdings` is {stock: (shares, price paid, day bought)}. The day may be left out."""
    money, holdings = float(money or SETTINGS["money"]), holdings or {}
    index = load_json(XRAY / "index.json")
    past, limits = past_tries(index["made_at"]), safety_limits(index, money, holdings, booked)
    holdings = {stock: values[:2] for stock, values in holdings.items()}
    orders = [one_order(row, money, *holdings.get(row["stock"], (0, None)), past.get(row["stock"]), index["uses_data_until"], bool(limits["stop_buying"]))
              for row in index["stocks"]]
    orders.sort(key=lambda order: (ORDER.index(order["action"]), -order["cost"], order["stock"]))
    return {"until": index["uses_data_until"], "money": money, "orders": orders, "limits": limits}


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
            lines += [f"Loss if it falls to the stop loss: {rupees(order['could_lose'])}. {order['after_stop']}",
                      f"Profit if it reaches the target: {rupees(order['could_make'])}"]
        if "hold_till" in order:
            lines.append(f"Hold till about {day_text(order['hold_till'])}, or until the stop loss or target is reached")
    return "\n".join(lines)


def daily_message(money=None, holdings=None, booked=None):
    """The whole day in one message. Stocks to wait for are kept to one line."""
    day = todays_orders(money, holdings, booked)
    act = [order for order in day["orders"] if order["action"] in ("BUY", "SELL")]
    hold = [order for order in day["orders"] if order["action"] == "HOLD"]
    wait = [order["name"] for order in day["orders"] if order["action"] == "WAIT"]
    closed = date.fromisoformat(day["until"])
    parts = [f"Fivefold: orders for the next market day\nPrices of {closed.day} {closed:%B %Y}. Total capital: {rupees(day['money'])}"]
    if day["limits"]["stop_buying"]:
        parts.append("🛑 Stop buying. " + day["limits"]["stop_buying"])
    parts += [order_text(order) for order in act] or ["Nothing to buy or sell today."]
    parts += [order_text(order) for order in hold]
    if wait:
        parts.append("⏳ Wait: " + ", ".join(wait))
    return "\n\n".join(parts + ["A student project for practice. Not investment advice. You can lose money."])
