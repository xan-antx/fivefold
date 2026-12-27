"""The long page of one stock: why the order makes sense, and, in developer mode, how it was made and tested."""
from functools import lru_cache

import pandas as pd

from .config import ROOT, load_config
from .data import load_dataset
from .orders import NAMES, XRAY, rupees
from .pipeline import load_json
from .final import FROZEN, OURS, STUDIES, VOTES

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
    if saw["votes"]["dip"]:
        add(True, "A dip in a rising trend", "The price has come down a little while the longer trend is still up.")
    lead = year["stock"] - year["nifty"]
    add(lead > 0, "Did better than the market" if lead > 0 else "Did worse than the market",
        f"In one year it {'rose' if year['stock'] > 0 else 'fell'} {percent(year['stock'])}. The Nifty 50 {'rose' if year['nifty'] > 0 else 'fell'} {percent(year['nifty'])}.")
    if saw["votes"]["delivery"]:
        add(saw["votes"]["delivery"] > 0, "Buyers are keeping their shares" if saw["votes"]["delivery"] > 0 else "Holders are really selling",
            f"Shares taken for delivery are {saw['delivery_ratio']} times normal while the price {'rose' if saw['votes']['delivery'] > 0 else 'fell'}.")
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
def agents(code, order, capital, stop_buying=False):
    """The five agents. Each is one factor of the final rules, a fixed rule and not an AI. Every vote is worth 1%."""
    rules, page = load_config(FROZEN)["places"], load_json(XRAY / f"{code}.json")
    index = load_json(XRAY / "index.json")
    row = next(row for row in index["stocks"] if row["stock"] == code)
    saw, stopped = page["agents"], row["level_broken"]
    votes, lead = saw["votes"], saw["strength_lead"]
    side = lambda above: "above" if above else "below"
    sees = {
        "trend": {1: "Price above EMA 200, and EMA 50 above EMA 200", -1: "Price below EMA 200, and EMA 50 below EMA 200",
                  0: f"Price {side(saw['above_200'])} EMA 200, but the averages do not agree"}[votes["trend"]],
        "dip": "Rising trend, and the price is below EMA 50" if votes["dip"] else f"Price {side(saw['above_50'])} EMA 50, " + ("no dip now" if saw["above_50"] else "but the trend is not rising"),
        "strength": "No number today" if lead is None else f"{abs(lead) * 100:.1f} points {'ahead of' if lead > 0 else 'behind'} the Nifty in 6 months. It acts from 5",
        "delivery": f"Delivery is {saw['delivery_ratio']} times normal. It acts from 1.10",
        "volatility": f"India VIX is higher than on {saw['volatility_rank']:.0%} of days this year. It acts above 80%",
    }
    questions = {"trend": "Is the long trend up?", "dip": "Is it cheaper than usual in a rising trend?", "strength": "Is it stronger than the market?",
                 "delivery": "Do buyers really keep the shares?", "volatility": "Is the market nervous?"}
    says = {1: "Votes for buying more", 0: "Does not vote", -1: "Votes for holding less"}
    points = lambda share: round(share * 100, 2)
    halved = stopped or stop_buying
    share = row["place_if_whole"] * (rules["broken_share"] if halved else 1)
    return {"start": points(rules["normal"]), "halved": halved, "safety": stop_buying, "half": rules["broken_share"], "decided_on": saw["decided_on"], "share": points(share), "rupees": round(capital * share),
            "steps": [{"name": f"{name.title()} agent", "looks_at": questions[name], "sees": sees[name], "says": says[votes[name]], "add": points(rules["one_vote"]) * votes[name]} for name in VOTES],
            "stop": row["what_proves_it_wrong"], "stopped": stopped, "price": order["price"], "shares": int(capital * share / order["price"] + 1e-9), "held": order["held"],
            "action": order["action"], "order_shares": order["shares"], "why": order["why"]}


@lru_cache(maxsize=1)
def closing_prices():
    config = load_config(FROZEN)
    return {period: load_dataset(STUDIES[period][1], STUDIES[period][2], config).close for period in OURS}


@lru_cache(maxsize=16)
def stock_record(code):
    """The backtest of one stock: profit in each period, next to keeping the same stock, and the last trades."""
    rows, trades = [], []
    for period in OURS:
        start, end, _ = STUDIES[period]
        fills = pd.read_csv(ROOT / "results" / "final" / period / "fills.csv", parse_dates=["date"])
        fills, close = fills[fills["stock"] == code], closing_prices()[period][code].loc[start:end]
        signed = fills["shares"].where(fills["side"] == "buy", -fills["shares"])
        profit = -(signed * fills["price"] + fills["fees"]).sum() + signed.sum() * close.iloc[-1]
        rows.append({"period": period, "buys": int((fills["side"] == "buy").sum()), "sales": int((fills["side"] == "sell").sum()),
                     "profit": round(float(profit)), "keeping": round(100_000 * float(close.iloc[-1] / close.iloc[0] - 1))})
        trades += [{"date": str(f.date.date()), "side": f.side, "shares": int(f.shares), "price": round(float(f.price), 2),
                    "stopped": f.reason.startswith("level")} for f in fills.itertuples()]
    return {"periods": rows, "trades": trades}


def short(metrics):
    """The numbers of one run that the pages show: Fivefold, holding and the Nifty."""
    return {name: {key: metrics["comparisons"][name]["without_interest"][key] for key in ("total_return", "max_drawdown", "calmar")}
            for name in ("strategy", "buy_and_hold", "same_exposure", "nifty")}


@lru_cache(maxsize=1)
def whole_test():
    """The backtest of the final rules: the ten stocks since 2010, the factor test, and the unseen test."""
    names, folder = ["strategy", "buy_and_hold", "nifty"], ROOT / "results" / "final"
    value, parts, periods = pd.Series(1.0, names), [], []
    for period in OURS:
        curve = pd.read_csv(folder / period / "curves.csv", parse_dates=["date"]).set_index("date")[names] / 1_000_000 * value
        parts.append(curve)
        value = curve.ffill().iloc[-1]
        metrics = load_json(folder / period / "metrics.json")
        periods.append({"period": period, **short(metrics), "win_rate": metrics["win_rate"], "costs": round(metrics["fees"] + metrics["slippage"]),
                        "target_months": metrics["targets"]["months_target_hit"], "months": metrics["targets"]["months"],
                        "safety": sum(name == "safety limit hit" for _, name in metrics["safety_events"]), "planned_loss": metrics["worst_planned_loss"]})
    joined = pd.concat(parts).ffill() * 1_000_000  # Yahoo has no Nifty value on a few days, so the last one is kept
    weeks, proofs, unseen = joined[::-1].iloc[::5][::-1], load_json(folder / "proofs.json"), load_json(folder / "unseen" / "metrics.json")
    cases, falls = {}, {}
    for row in proofs["cases"]:
        cases.setdefault(row["case"], {})[row["period"]] = row["total_return"]
        falls.setdefault(row["case"], {})[row["period"]] = row["max_drawdown"]
    everything = cases["all five factors"]
    return {"dates": [str(day.date()) for day in weeks.index], "value": {name: weeks[name].round(0).tolist() for name in names},
            "final": joined.iloc[-1].round(0).to_dict(), "largest_fall": (joined / joined.cummax() - 1).min().round(4).to_dict(), "periods": periods,
            "costs": sum(row["costs"] for row in periods),
            "added": [{"agent": f"{name.title()} agent", **{period: everything[period] - cases[f"without {name}"][period] for period in OURS}} for name in VOTES],
            "limits_cost": [row for label, case in (("Stop loss", "no stop loss"), ("Overall limit", "no overall safety limit")) for row in (
                {"agent": f"{label}: return", **{period: everything[period] - cases[case][period] for period in OURS}},
                {"agent": f"{label}: largest fall", **{period: falls[case][period] - falls["all five factors"][period] for period in OURS}})],
            "higher_costs": {case: cases[case] for case in ("costs x2", "costs x3")},
            "future_check": {"dates": len(proofs["leak_test"]), "passed": proofs["leak_test_passed"]},
            "unseen": {**short(unseen), "stocks": load_config(FROZEN)["unseen_stocks"], "checks": unseen["checks"], "run_at": unseen["run_at"], "commit": unseen["commit"][:7],
                       "win_rate": unseen["win_rate"], "target_months": unseen["targets"]["months_target_hit"], "months": unseen["targets"]["months"]}}
