"""Replays the frozen rules up to one day and describes that day. Nothing after the day is ever loaded."""
from collections import namedtuple
from functools import lru_cache

import pandas as pd

from fivefold import indicators as ind
from fivefold.data import load_dataset
from fivefold.decision import build_signals
from fivefold.engine import run_backtest
from fivefold.explain import make_card, what_went_wrong
from fivefold.pipeline import load_json
from fivefold.risk import raise_stop

from .saved import read_run
from .settings import DATA, SITE, NotFound, config_for, group_of, run_id

ORDER = ["BUY", "SELL", "HOLD", "STAY OUT"]
OWN = ("trend", "strength", "delivery")
Replay = namedtuple("Replay", "data signals result")


@lru_cache(4)
def sessions(group):
    """Every trading day in the saved files. Only the dates are read here, never a price."""
    folder = DATA / SITE["groups"][group]["folder"]
    stock = config_for(SITE["groups"][group].get("versions", list(SITE["versions"]))[0], group)["universe"][0]
    days = pd.DatetimeIndex(pd.read_csv(folder / f"{stock}.csv", usecols=["date"], parse_dates=["date"])["date"])
    fixes = pd.read_csv(folder / "corrections.csv", parse_dates=["date"])
    return days.difference(fixes.loc[(fixes["action"] == "drop") & (fixes["stock"] == stock), "date"])


@lru_cache(48)
def run_until(version, group, period, day):
    """The strategy from the start of its period to `day`, using only data up to `day`."""
    config = config_for(version, group)
    folder = DATA / SITE["groups"][group]["folder"]
    data = load_dataset(day, folder, config)
    signals = build_signals(data, config)
    result = run_backtest(data, signals, config, config["periods"][period][0], day)
    result.events["date"] = pd.to_datetime(result.events["date"])  # an empty table has no date type yet
    return Replay(data, signals, result)


def find_period(version, group, day):
    """The test period that a day belongs to."""
    periods = config_for(version, group)["periods"]
    for name in SITE["groups"][group]["periods"]:
        start, end = map(pd.Timestamp, periods[name])
        if start <= day <= end:
            return name
    raise NotFound(f"There is no test period on {day:%d %b %Y} for these stocks.")


def move_to(version, group, date, step=0):
    """The trading day on or before `date`, moved by some sessions, and whether we can go further."""
    periods = config_for(version, group)["periods"]
    allowed = SITE["groups"][group]["periods"]
    days = sessions(group)
    days = days[(days >= periods[allowed[0]][0]) & (days <= periods[allowed[-1]][1])]
    place = max(0, days.searchsorted(pd.Timestamp(date), side="right") - 1)
    place = min(len(days) - 1, max(0, place + step))
    return days[place], {"back": place > 0, "forward": place < len(days) - 1, "first": days[0], "last": days[-1]}


# One day --------------------------------------------------------------------------------------
def short_why(card, config, own):
    """Who voted which way, and the rule that decided."""
    sides = {side: [row["factor"] for row in card["votes"] if row["vote"] == side] for side in (1, -1)}
    parts = [f"{' and '.join(filter(None, [', '.join(names[:-1]), names[-1]]))} {word}."
             for names, word in ((sides[1], "in favour"), (sides[-1], "against")) if names]
    last = [line for line in card["why"].split(". ") if not line.startswith("New decisions")][-1].rstrip(".")
    if last.startswith("We need"):  # say what the number is
        count = {2: "two", 3: "three"}[sum(name in OWN for name in config["factors"]["active"])]
        last = f"The first {count} votes add up to {f'{own:+d}'.replace('-', chr(0x2212)) if own else 0}; a buy needs {config['decision']['min_own_votes']:+d}"
    last = last.replace("That is", "The score is", 1)
    return " ".join((parts or ["No factor has a strong view."]) + [last + "."])


def day_card(run, config, day, stock):
    card = make_card(run.data, run.signals, run.result, config, day, stock)
    closes = run.data.close[stock].ffill()
    card["votes"] = [row for row in card["votes"] if row["counted"]]
    card.update(company=SITE["stock_names"][stock], short=short_why(card, config, int(run.signals.own.at[day, stock])), day_change=closes.pct_change().at[day],
                decided_today=run.signals.decide is None or bool(run.signals.decide.at[day]))
    if card["entry"] is not None:
        held = card["action"] != "BUY"
        card["levels"] = [{"name": name, "price": card[name.lower()], "place": place} for name, place in
                          zip(("Stop", "Entry", "Target"), scale([card["stop"], card["entry"], card["target"]], card["close"]))]
        card["close_place"] = scale([card["close"]], card["stop"], card["entry"], card["target"])[0]
        card["open_return"] = card["close"] / card["entry"] - 1 if held else None
        card["open_profit"] = card["shares"] * (card["close"] - card["entry"]) if held else None
        card["value"] = card["shares"] * (card["close"] if held else card["entry"])
        card["loss_at_stop"] = card["shares"] * (card["stop"] - card["entry"])
    return card


def scale(prices, *others):
    """Where each price sits between the lowest and highest of all of them, from 0 to 1."""
    low, high = min([*prices, *others]), max([*prices, *others])
    return [(price - low) / (high - low) if high > low else 0.5 for price in prices]


def mood(run, config, day):
    """The two market-wide votes, and whether the Nifty is above its long average."""
    stock, rules = run.data.close.columns[0], config["factors"]
    rows = []
    for name in ("fear", "panic"):
        factor = run.signals.factors[name]
        rows.append({"name": factor.name, "vote": int(factor.vote.at[day, stock]), "reason": factor.reason(day, stock),
                     "gauge": gauge(name, factor.value.at[day, stock], rules)})
    nifty = run.data.nifty["close"].dropna()
    average = ind.ema(nifty, config["risk"]["resume_ema"])
    gap, votes = nifty.iloc[-1] / average.iloc[-1] - 1, [row["vote"] for row in rows]
    word = {-2: "Fearful", 2: "Calm"}.get(sum(votes), "Uneasy" if -1 in votes else "Ordinary")
    size = None if run.signals.size is None else float(run.signals.size.at[day])
    effect = {None: "These two votes count towards each stock's score.", 1.0: "New buys are full size.",
              0.5: "New buys are half size.", 0.0: "No new buys are allowed."}
    return {"word": word, "effect": effect[size], "rows": rows,
            "nifty": {"close": nifty.iloc[-1], "date": nifty.index[-1], "gap": gap, "days": config["risk"]["resume_ema"]},
            "vix": run.data.vix.dropna().iloc[-1]}


def describe_day(version, group, day, period=None):
    """All cards, the account and the market mood after the close of one day."""
    period = period or find_period(version, group, day)
    config, run = config_for(version, group), run_until(version, group, period, day)
    day = run.data.days[-1]
    cards = sorted((day_card(run, config, day, stock) for stock in config["universe"]),
                   key=lambda card: ORDER.index(card["action"]))
    account, capital = run.result.equity.iloc[-1], config["risk"]["start_capital"]
    count = {action: sum(card["action"] == action for card in cards) for action in ORDER}
    return {"date": day, "version": version, "group": group, "period": period, "run": run_id(version, group, period),
            "headline": headline(cards, count), "count": count, "cards": cards, "mood": mood(run, config, day),
            "decided_today": cards[0]["decided_today"],
            "account": {"equity": account["equity"], "cash": account["cash"], "positions": int(account["positions"]),
                        "most": config["risk"]["max_positions"], "return": account["equity"] / capital - 1, "capital": capital,
                        "invested": 1 - account["cash"] / account["equity"], "start": run.result.equity.index[0]}}


def headline(cards, count):
    """The answer in one line: what to do at the next open."""
    names = {action: ", ".join(card["company"] for card in cards if card["action"] == action) for action in ORDER}
    orders = [f"{word} {names[action]}" for action, word in (("BUY", "Buy"), ("SELL", "Sell")) if count[action]]
    if orders:
        return ". ".join(orders) + "."
    kept = count["HOLD"]
    return "No orders for the next open. " + (f"Keep {kept} position{'s' if kept > 1 else ''}." if kept else "Nothing is held.")


# One stock ------------------------------------------------------------------------------------
def candles(data, stock, first=None, last=None):
    frame = pd.DataFrame({name: getattr(data, name)[stock] for name in ("open", "high", "low", "close")}).loc[first:last].dropna()
    return [[day, *row] for day, row in zip(frame.index, frame.round(2).to_numpy().tolist())]


def stop_path(trade, data, signals, events, risk):
    """The stop for each day of one trade, rebuilt from the rules. A test checks that it ends at the saved stop."""
    stock, held = trade["stock"], slice(trade["entry_date"], trade["exit_date"])
    closes, ranges = data.close[stock].ffill().loc[held], signals.atr[stock].loc[held]
    hits = {(day.year, day.month): day for day in events.loc[events["event"] == "month target hit", "date"]}
    stop, highest, path = trade["first_stop"], 0.0, []
    for day, close, atr in zip(closes.index, closes, ranges):
        path.append([day, stop])  # the stop that was active during this day
        highest = max(highest, close)
        hit = hits.get((day.year, day.month))
        tight = hit is not None and hit <= day
        stop = raise_stop(stop, highest, atr, risk["tight_stop_atr" if tight else "stop_atr"])
    return path


def trade_view(trade, data, signals, events, risk):
    return {**{key: trade[key] for key in ("stock", "signal_date", "entry_date", "entry_price", "shares", "first_stop", "exit_date",
                                           "exit_price", "exit_reason", "last_stop", "profit", "return", "planned_loss", "sessions_held")},
            "stops": stop_path(trade, data, signals, events, risk)}


def gauge(name, value, rules):
    """A raw factor number on a scale, with the levels where the vote changes."""
    own = rules[name]
    low, high, unit = {"strength": (-0.30, 0.30, "points"), "delivery": (0.5, 1.7, "ratio"), "fear": (0.0, 1.0, "percent"),
                       "panic": (-3.0, 4.0, "z"), "trend": (-0.30, 0.30, "percent_signed")}[name]
    if name == "strength":
        marks = [(-own["margin"], "-1"), (own["margin"], "+1")]
    elif name == "delivery":
        marks = [(own["min_ratio"], "votes")]
    elif name == "fear":
        marks = [(own["calm_below"], "+1 below"), (own["fear_above"], "-1 above")]
    elif name == "panic":
        marks = [(own["calm_z"], "+1 below"), (own["spike_z"], "-1 above")]
    else:
        marks = [(0.0, "200-day average")]

    def place(number):
        return min(1.0, max(0.0, (number - low) / (high - low)))
    return {"unit": unit, "value": value, "place": None if pd.isna(value) else place(value),
            "marks": [{"value": at, "label": label, "place": place(at)} for at, label in marks]}


def factor_details(version, run, config, day, stock):
    """The five votes with their numbers, their meaning, and whether removing them hurt the old results."""
    removal = {row["removed"]: row for row in load_json(DATA.parent / "results" / SITE["versions"][version]["proofs"])["factor_removal"]}
    rows = []
    for name in config["factors"]["active"]:
        factor = run.signals.factors[name]
        rows.append({"id": name, "name": factor.name, "vote": int(factor.vote.at[day, stock]), "reason": factor.reason(day, stock),
                     "job": "Chooses the stock" if name in OWN else "Sets the size" if run.signals.size is not None else "Joins the score",
                     "gauge": gauge(name, factor.value.at[day, stock], config["factors"]), **SITE["factors"][name],
                     "calmar_change": removal[name]["calmar_change"]})
    return rows


def risk_panel(run, config, day, stock, card):
    """How the size comes from the risk rules, with today's numbers."""
    risk, atr = config["risk"], run.signals.atr.at[day, stock]
    equity = run.result.equity["equity"].iloc[-1]
    width = risk["stop_atr"] * atr
    limits = {"risk": equity * risk["risk_per_trade"] / width, "weight": equity * risk["max_weight"] / card["close"]}
    return {"equity": equity, "atr": atr, "atr_share": atr / card["close"], "stop_atr": risk["stop_atr"], "width": width,
            "risk_share": risk["risk_per_trade"], "risk_money": equity * risk["risk_per_trade"], "max_weight": risk["max_weight"],
            "weight_money": equity * risk["max_weight"], "by_risk": int(limits["risk"]), "by_weight": int(limits["weight"]),
            "binding": min(limits, key=limits.get)}


@lru_cache(64)
def stock_page(version, stock):
    group = group_of(stock, version)
    period = SITE["groups"][group]["periods"][-1]
    day, _ = move_to(version, group, "2100-01-01")
    config, run = config_for(version, group), run_until(version, group, period, day)
    card = day_card(run, config, day, stock)
    trades = []
    for name, saved in SITE["runs"].items():
        if (saved["version"], saved["group"]) == (version, group):
            _, _, log, events = read_run(name)
            trades += [{"run": name, "period": saved["short"], "tag": saved["tag"], "number": number,
                        **trade_view(trade, run.data, run.signals, events, config["risk"])}
                       for number, trade in log[log["stock"] == stock].iterrows()]
    trades.sort(key=lambda trade: trade["entry_date"])
    profits = [{"period": saved["short"], "tag": saved["tag"], "trades": len(mine), "profit": sum(t["profit"] for t in mine),
                "wins": sum(t["profit"] > 0 for t in mine)}
               for name, saved in SITE["runs"].items() if (mine := [t for t in trades if t["run"] == name])]
    return {"stock": stock, "company": SITE["stock_names"][stock], "group": group, "date": day, "card": card,
            "candles": candles(run.data, stock), "trades": trades, "record": profits, "mood": mood(run, config, day),
            "factors": factor_details(version, run, config, day, stock), "risk": risk_panel(run, config, day, stock, card)}


# Time Machine ---------------------------------------------------------------------------------
def moment(version, group, date, step, stock, sessions_back=130):
    """One past day. Every price, vote and trade here is computed from data up to that day only."""
    day, moves = move_to(version, group, date, step)
    period = find_period(version, group, day)
    config, run = config_for(version, group), run_until(version, group, period, day)
    if stock not in config["universe"]:
        raise NotFound(f"{stock!r} is not in this list of stocks.")
    view = describe_day(version, group, day, period)
    trades = run.result.trades
    mine = trades[trades["stock"] == stock] if len(trades) else trades
    known = run.data.days[max(0, len(run.data.days) - sessions_back)]
    view.update(stock=stock, moves=moves, candles=candles(run.data, stock, known),
                trades=[{**trade_view(trade, run.data, run.signals, run.result.events, config["risk"]),
                         "open": trade["exit_reason"] == "open at end"} for _, trade in mine.iterrows() if trade["exit_date"] >= known],
                can_reveal=day < pd.Timestamp(config["periods"][period][1]),
                equity=[[when, value] for when, value in run.result.equity["equity"].items()])
    return view


def reveal(version, group, date, stock, after=30):
    """What happened next. This is the only Time Machine answer that reads past the chosen day."""
    day, _ = move_to(version, group, date)
    period = find_period(version, group, day)
    config = config_for(version, group)
    end = pd.Timestamp(config["periods"][period][1])
    full = run_until(version, group, period, end)
    _, _, trades, events = read_run(run_id(version, group, period))
    match = trades[(trades["stock"] == stock) & (trades["signal_date"] <= day) & (trades["exit_date"] > day)]
    days = full.data.days
    if match.empty:
        until = days[min(len(days) - 1, days.get_loc(day) + after)]
        closes = full.data.close[stock].ffill()
        return {"trade": None, "candles": candles(full.data, stock, day, until), "until": until, "sessions": days.get_loc(until) - days.get_loc(day),
                "move": closes.at[until] / closes.at[day] - 1}
    trade = match.iloc[0]
    until = days[min(len(days) - 1, days.get_loc(trade["exit_date"]) + 5)]
    return {"trade": {**trade_view(trade, full.data, full.signals, events, config["risk"]), "number": int(match.index[0]),
                      "run": run_id(version, group, period)},
            "candles": candles(full.data, stock, day, until), "until": until, "story": story(trade, full, config)}


def story(trade, run, config):
    return what_went_wrong(trade, run.signals, run.data, config) if trade["profit"] < 0 else []


def one_trade(name, number):
    """One row of the trade log with its prices, its stop, and what went wrong if it lost money."""
    if name not in SITE["runs"] or SITE["versions"][SITE["runs"][name]["version"]]["kind"] != "votes" or number not in read_run(name)[2].index:
        raise NotFound("There is no such trade.")
    setup = SITE["runs"][name]
    _, _, trades, events = read_run(name)
    trade, config = trades.loc[number], config_for(setup["version"], setup["group"])
    run = run_until(setup["version"], setup["group"], setup["period"], pd.Timestamp(config["periods"][setup["period"]][1]))
    days = run.data.days
    first = days[max(0, days.get_loc(trade["entry_date"]) - 40)]
    last = days[min(len(days) - 1, days.get_loc(trade["exit_date"]) + 10)]
    votes = [{"factor": factor.name, "vote": int(factor.vote.at[trade["signal_date"], trade["stock"]]),
              "reason": factor.reason(trade["signal_date"], trade["stock"])} for name in config["factors"]["active"] for factor in [run.signals.factors[name]]]
    return {**trade_view(trade, run.data, run.signals, events, config["risk"]), "company": SITE["stock_names"][trade["stock"]],
            "costs": trade["entry_fees"] + trade["exit_fees"] + trade["slippage"], "candles": candles(run.data, trade["stock"], first, last),
            "votes": votes, "story": story(trade, run, config), "run": name, "number": number}


def moments(version, group):
    """Shortcuts: fixed famous days, and the best and worst finished trades of the last period."""
    period = SITE["groups"][group]["periods"][-1]
    trades = read_run(run_id(version, group, period))[2]
    closed = trades[trades["exit_reason"] != "open at end"]
    worst, best = closed.loc[closed["profit"].idxmin()], closed.loc[closed["profit"].idxmax()]
    return ([{"name": name, "date": trade["signal_date"], "stock": trade["stock"]} for name, trade in
             ((f"Worst trade, {SITE['groups'][group]['short']}", worst), (f"Best trade, {SITE['groups'][group]['short']}", best))]
            + [{key: item[key] for key in ("name", "date", "stock")} for item in SITE["moments"] if item["group"] == group])
