"""The long page of one stock: why the order makes sense, and, in developer mode, how it was made and tested."""
from functools import lru_cache

import pandas as pd

from .config import OLD, RAW, ROOT, load_config
from .data import load_dataset
from .orders import NAMES, XRAY, rupees
from .pipeline import load_json
from .v4 import FROZEN_V4, PERIODS

ABOUT = {
    "RELIANCE": "Oil and chemicals, retail stores, and the Jio mobile network.", "HDFCBANK": "A large private bank.",
    "ICICIBANK": "A large private bank.", "SBIN": "India's largest government-owned bank.",
    "INFY": "Software and IT services for companies around the world.", "TCS": "Software and IT services for companies around the world.",
    "ITC": "Cigarettes, packaged food, paper and farm products.", "HINDUNILVR": "Everyday products such as soap, tea and shampoo.",
    "LT": "Large construction and engineering projects.", "BHARTIARTL": "Mobile and internet services in India and Africa.",
}


def percent(value, digits=1):
    return f"{abs(value) * 100:.{digits}f}%"


def reasons(code, average_20, average_50, average_200):
    """Good points and points to watch, each made from one real number."""
    page = load_json(XRAY / f"{code}.json")
    price, saw = page["2_levels"]["close"], page["agents"]
    year, company = page["4_why_it_moved"]["returns"]["one year"], (page["5_company_today"] or {}).get("numbers", {})
    good, watch = [], []

    def add(is_good, title, text):
        (good if is_good else watch).append({"title": title, "text": text})

    far = price / average_200 - 1
    add(far > 0, "Long-term trend is up" if far > 0 else "Long-term trend is down",
        f"The price is {percent(far)} {'above' if far > 0 else 'below'} its 200-day average.")
    if price > average_20 > average_50:
        add(True, "Short-term trend is up", "The price is above EMA 20, and EMA 20 is above EMA 50.")
    elif price < average_20 < average_50:
        add(False, "Short-term trend is down", "The price is below EMA 20, and EMA 20 is below EMA 50.")
    else:
        add(price > average_50, "Above EMA 50" if price > average_50 else "Below EMA 50",
            f"EMA 50 is the average price of about 50 days. It is at {rupees(average_50, 2)}.")
    if saw["dip"]:
        add(True, "A dip in a rising trend", "The price has come down a little while the longer trend is still up.")
    lead = year["stock"] - year["nifty"]
    add(lead > 0, "Did better than the market" if lead > 0 else "Did worse than the market",
        f"In one year it {'rose' if year['stock'] > 0 else 'fell'} {percent(year['stock'])}. The Nifty 50 {'rose' if year['nifty'] > 0 else 'fell'} {percent(year['nifty'])}.")
    if saw["delivery_vote"]:
        add(saw["delivery_vote"] > 0, "Buyers are keeping their shares" if saw["delivery_vote"] > 0 else "Holders are really selling",
            f"Shares taken for delivery are {saw['delivery_ratio']} times normal while the price {'rose' if saw['delivery_vote'] > 0 else 'fell'}.")
    for key, up, down, words in (("revenue growth", "Sales are growing", "Sales are falling", "Sales {way} {n} against the same quarter last year."),
                                 ("earnings growth", "Profit is growing", "Profit is falling", "Profit {way} {n} against the same quarter last year.")):
        value = company.get(key)
        if value:
            add(value > 0, up if value > 0 else down, words.format(way="grew" if value > 0 else "fell", n=percent(value)))
    month = page["6_track_record"]["periods"]["one month"]
    if month["average"] is not None and month["similar_weeks"] >= 20 and month["average"] < month["ordinary_week_average"]:
        add(False, "Similar weeks were not special", f"After {month['similar_weeks']} similar weeks, the average next month was {month['average']:+.1%}. "
                                                     f"Normal is {month['ordinary_week_average']:+.1%}.")
    return {"about": ABOUT[code], "good": good, "watch": watch}


# Developer mode --------------------------------------------------------------------------------
def agents(code, order, capital):
    """The five agents. Each is one fixed rule in v4.py, not an AI. Together they give the share of the capital."""
    config, page = load_config(FROZEN_V4)["places"], load_json(XRAY / f"{code}.json")
    row = next(row for row in load_json(XRAY / "index.json")["stocks"] if row["stock"] == code)
    saw, stopped = page["agents"], row["level_broken"]
    points = lambda share: round(share * 100, 2)
    trend_words = {1: "Rising trend", 0: "No clear trend", -1: "Falling trend"}[saw["trend"]]
    steps = [
        {"name": "Portfolio agent", "looks_at": "How to split the capital", "sees": "Ten stocks, one equal place for each, and a reserve",
         "says": f"Start with {points(config['normal']):g}%", "add": points(config["normal"])},
        {"name": "Trend agent", "looks_at": "Price, EMA 50 and EMA 200", "sees": trend_words + (", and the price is below EMA 50: a dip" if saw["dip"] else ", no dip"),
         "says": "Buy more on the dip" if saw["dip"] else "No change", "add": points(config["dip_extra"]) if saw["dip"] else 0},
        {"name": "Delivery agent", "looks_at": "Shares really taken home by buyers", "sees": f"{saw['delivery_ratio']} times normal. It acts from 1.10",
         "says": {1: "Real buying, add", 0: "No change", -1: "Real selling, take away"}[saw["delivery_vote"]], "add": points(config["delivery_extra"]) * saw["delivery_vote"]},
        {"name": "Volatility agent", "looks_at": "India VIX, how nervous the market is", "sees": f"Higher than on {saw['volatility_rank']:.0%} of days this year. It acts above 80%",
         "says": "Nervous market, buy a little more" if saw["volatility_high"] else "No change", "add": points(config["fear_extra"]) if saw["volatility_high"] else 0},
        {"name": "Risk agent", "looks_at": "The stop loss", "sees": f"{'Below' if stopped else 'Above'} the stop loss of {rupees(row['what_proves_it_wrong'], 2)}",
         "says": "Cut the place in half" if stopped else "Full place allowed", "times": config["broken_share"] if stopped else 1},
    ]
    share = row["place_if_whole"] * (config["broken_share"] if stopped else 1)
    return {"steps": steps, "decided_on": saw["decided_on"], "share": points(share), "rupees": round(capital * share), "price": order["price"],
            "shares": int(capital * share / order["price"]), "held": order["held"], "action": order["action"], "order_shares": order["shares"]}


@lru_cache(maxsize=1)
def closing_prices():
    config = load_config(FROZEN_V4)
    return {period: load_dataset(end, folder, config).close for period, (_, end, folder) in PERIODS.items()}


@lru_cache(maxsize=16)
def stock_record(code):
    """The backtest of one stock: profit in each period, next to keeping the same stock, and the last trades."""
    rows, trades = [], []
    for period, (start, end, _) in PERIODS.items():
        fills = pd.read_csv(ROOT / "results" / "v4" / period / "fills.csv", parse_dates=["date"])
        fills, close = fills[fills["stock"] == code], closing_prices()[period][code].loc[start:end]
        signed = fills["shares"].where(fills["side"] == "buy", -fills["shares"])
        profit = -(signed * fills["price"] + fills["fees"]).sum() + signed.sum() * close.iloc[-1]
        rows.append({"period": period, "buys": int((fills["side"] == "buy").sum()), "sales": int((fills["side"] == "sell").sum()),
                     "profit": round(float(profit)), "keeping": round(100_000 * float(close.iloc[-1] / close.iloc[0] - 1))})
        trades += [{"date": str(f.date.date()), "side": f.side, "shares": int(f.shares), "price": round(float(f.price), 2),
                    "stopped": f.reason.startswith("level")} for f in fills.itertuples()]
    return {"periods": rows, "trades": trades}


@lru_cache(maxsize=1)
def whole_test():
    """The backtest of all ten stocks: 10 lakh carried through the three periods, and what each agent added."""
    daily, names = pd.read_csv(ROOT / "reports" / "v4_daily_values.csv", parse_dates=["date"]), ["strategy", "buy_and_hold", "nifty"]
    value, parts, periods, costs = pd.Series(1.0, names), [], [], 0.0
    for period, part in daily.groupby("period", sort=True):
        curve = part.set_index("date")[names] / 1_000_000 * value
        parts.append(curve)
        value = curve.ffill().iloc[-1]
        metrics = load_json(ROOT / "results" / "v4" / period / "metrics.json")
        costs += metrics["fees"] + metrics["slippage"]
        periods.append({"period": period, **{name: {key: metrics["comparisons"][name]["without_interest"][key] for key in ("total_return", "max_drawdown")}
                                             for name in names}})
    joined = pd.concat(parts).ffill() * 1_000_000  # Yahoo has no Nifty value on a few days, so the last one is kept
    weeks, proofs = joined[::-1].iloc[::5][::-1], load_json(ROOT / "results" / "v4" / "proofs.json")
    cases = {row["case"]: {} for row in proofs["without_one_rule"]}
    for row in proofs["without_one_rule"]:
        cases[row["case"]][row["period"]] = row["total_return"]
    labels = {"no dip rule": "Trend agent", "no delivery rule": "Delivery agent", "no fear rule": "Volatility agent", "no half sale when the level breaks": "Risk agent"}
    return {"dates": [str(day.date()) for day in weeks.index], "value": {name: weeks[name].round(0).tolist() for name in names},
            "final": joined.iloc[-1].round(0).to_dict(), "largest_fall": (joined / joined.cummax() - 1).min().round(4).to_dict(), "periods": periods, "costs": round(costs),
            "added": [{"agent": label, **{period: round(cases["V4"][period] - cases[case][period], 4) for period in cases["V4"]}} for case, label in labels.items()],
            "future_check": {"dates": len(proofs["leak_test"]), "passed": proofs["leak_test_passed"]},
            "random_signals": {period: row["share_beaten_calmar"] for period, row in proofs["moved_signals"].items()}}
