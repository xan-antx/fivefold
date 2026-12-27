"""The engine: own all ten stocks, and let the factors only make each place bigger or smaller.

The final rules in final.py use this engine too, with five votes and the safety limits.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pandas as pd

from . import factors
from . import indicators as ind
from .config import OLD, RAW, RESULTS, ROOT, load_config
from .costs import buy_fee_rate, buy_fees, buy_price, fixed_fee, sell_fees, sell_price
from .data import load_dataset
from .decision import week_end_days
from .engine import equal_parts, fill_stop, nifty_growth
from .interest import interest_pot
from .metrics import curve_metrics, period_returns, target_metrics

FROZEN_V4 = ROOT / "config_v4_frozen.yaml"
FOLDER = RESULTS / "v4"
PERIODS = {"2010-2015": ("2010-01-01", "2015-12-31", OLD), "2016-2023": ("2016-01-01", "2023-12-31", RAW),
           "2024-2026": ("2024-01-01", "2026-12-24", RAW)}


@dataclass
class V4Signals:
    delivery: pd.DataFrame   # +1, 0 or -1 per stock
    dip: pd.DataFrame        # True on a dip inside an uptrend
    fear_high: pd.Series     # True when India VIX is in its highest 20%
    atr: pd.DataFrame
    decide: pd.Series        # True on the last session of each week
    factors: dict            # for the explanations
    share: pd.DataFrame = None        # final rules: the place of each stock from the five votes
    nifty_streak: pd.Series = None    # final rules: sessions in a row that the Nifty closed above its long average


def build_v4_signals(data, config):
    settings = config["factors"]
    trend = factors.trend(data, settings["trend"])
    delivery = factors.delivery(data, settings["delivery"])
    fear = factors.fear(data, settings["fear"])
    below_fast = data.close < ind.ema(data.close, settings["trend"]["fast_ema"])
    return V4Signals(delivery=delivery.vote, dip=(trend.vote == 1) & below_fast, fear_high=fear.vote.iloc[:, 0] == -1,
                     atr=ind.atr(data.high, data.low, data.close, config["places"]["atr_days"]),
                     decide=week_end_days(data.days), factors={"trend": trend, "delivery": delivery, "fear": fear})


def place(dip, delivery, fear_high, broken, rules):
    """The share of the account that one stock should have."""
    share = rules["normal"] + rules["dip_extra"] * bool(dip) + rules["delivery_extra"] * int(delivery) \
        + rules["fear_extra"] * bool(fear_high)
    return share * rules["broken_share"] if broken else share


@dataclass
class Holding:
    shares: int = 0
    level: float = 0.0       # "what proves it wrong"
    highest: float = 0.0     # highest close since we bought it, or since it recovered
    broken: bool = False


@dataclass
class V4Result:
    equity: pd.DataFrame     # equity and cash per day
    fills: pd.DataFrame      # every single buy and sale
    decisions: pd.DataFrame  # one row per stock on each decision day
    holdings: dict
    events: list = None          # days on which the overall safety limit started or ended
    worst_planned_loss: float = 0.0  # largest loss at the stop loss right after a purchase, as a share of the account
    safe: bool = False           # True if the account ends in safety mode


def run_v4(data, signals, config, start, end):
    rules, costs = config["places"], config["costs"]
    stocks, days = list(data.close.columns), data.days
    opens, lows, closes = data.open.to_numpy(), data.low.to_numpy(), data.close.ffill().to_numpy()
    delivery, dip, atr = signals.delivery.to_numpy(), signals.dip.to_numpy().astype(int), signals.atr.to_numpy()
    fear_high, decide = signals.fear_high.to_numpy(), signals.decide.to_numpy()
    first, last = days.searchsorted(pd.Timestamp(start)), days.searchsorted(pd.Timestamp(end), side="right") - 1
    cash = equity = float(rules["start_capital"])
    held, orders = {stock: Holding() for stock in stocks}, {}
    fills, history, decisions, events = [], [], [], []
    shares_wanted = None if signals.share is None else signals.share.to_numpy()
    safety, safe, waited, peak, planned = config.get("safety"), False, 0, equity, 0.0
    streak = None if signals.nifty_streak is None else signals.nifty_streak.to_numpy()

    def sell(s, shares, i, market_price, reason):
        nonlocal cash
        price = sell_price(market_price, costs)
        fees = sell_fees(shares * price, costs)
        cash += shares * price - fees
        held[stocks[s]].shares -= shares
        fills.append((days[i], stocks[s], "sell", shares, price, fees, shares * (market_price - price), reason))

    def buy(s, wanted, i, reason):
        nonlocal cash, planned
        price = buy_price(opens[i, s], costs)
        level = held[stocks[s]].level if held[stocks[s]].shares else price - rules["level_atr"] * atr[i - 1, s]
        if safety:  # a fall to the stop loss may never cost more than the limit; below the stop loss we never buy
            most = safety["loss_per_trade"] * equity / (price - level) if price > level else 0
            wanted = min(wanted, most - held[stocks[s]].shares)
        affordable = (cash - fixed_fee(costs)) / (price * (1 + buy_fee_rate(costs)))
        shares = int(max(0, min(wanted, affordable)))
        if shares:
            fees = buy_fees(shares * price, costs)
            cash -= shares * price + fees
            holding = held[stocks[s]]
            if holding.shares == 0:
                holding.level = level
            holding.shares += shares
            planned = max(planned, holding.shares * (price - level) / equity)
            fills.append((days[i], stocks[s], "buy", shares, price, fees, shares * (price - opens[i, s]), reason))

    for i in range(first - 1, last + 1):
        if i >= first:
            # 1. At the open: last night's orders. Sales first, then buys by Delivery, dip and alphabet.
            size = {stock: target * equity / opens[i, stocks.index(stock)] for stock, (target, _) in orders.items()
                    if not np.isnan(opens[i, stocks.index(stock)])}
            for stock, target in size.items():
                extra = held[stock].shares - int(target)
                if extra > 0:
                    sell(stocks.index(stock), extra, i, opens[i, stocks.index(stock)], orders[stock][1])
            def first_to_buy(stock):
                s = stocks.index(stock)
                return (-delivery[i - 1, s], -dip[i - 1, s], stock) if shares_wanted is None else (-shares_wanted[i - 1, s], stock)
            for stock in sorted(size, key=first_to_buy):
                if size[stock] > held[stock].shares:
                    buy(stocks.index(stock), size[stock] - held[stock].shares, i, orders[stock][1])
            orders = {}

            # 2. During the day: a level known before today is touched, so half is sold.
            for s, stock in enumerate(stocks):
                holding = held[stock]
                if holding.shares and not holding.broken:
                    price = fill_stop(holding.level, opens[i, s], lows[i, s])
                    if price is not None:
                        holding.broken = True
                        half = holding.shares - int(holding.shares * rules["broken_share"])
                        sell(s, half, i, price, "level broken, half sold")

            # 3. After the close: value the account and raise the levels that still hold.
            equity = cash + sum(held[stock].shares * closes[i, s] for s, stock in enumerate(stocks))
            history.append((days[i], equity, cash))
            for s, stock in enumerate(stocks):
                holding = held[stock]
                if holding.shares and not holding.broken:
                    holding.highest = max(holding.highest, closes[i, s])
                    holding.level = max(holding.level, holding.highest - rules["level_atr"] * atr[i, s])

            # The overall limit: too far below the highest value, so every holding is cut to half and nothing is bought.
            limit_hit = False
            if safety and safe:
                waited += 1
                if waited >= safety["resume_sessions"] and streak[i] >= safety["resume_sessions"]:
                    safe, peak = False, equity
                    events.append((days[i], "normal trading again"))
            elif safety:
                peak = max(peak, equity)
                if equity <= peak * (1 - safety["overall_fall"]):
                    safe, waited, limit_hit = True, 0, True
                    events.append((days[i], "safety limit hit"))

        # 4. Decide after the last close of the week, once before the very first day, and when the safety limit is hit.
        if decide[i] or i == first - 1 or limit_hit:
            for s, stock in enumerate(stocks):
                holding = held[stock]
                recovered = holding.broken and closes[i, s] > holding.level
                if recovered:
                    holding.broken, holding.highest = False, closes[i, s]
                    holding.level = closes[i, s] - rules["level_atr"] * atr[i, s]
                if shares_wanted is None:
                    target = place(dip[i, s], delivery[i, s], fear_high[i], holding.broken, rules)
                else:
                    target = shares_wanted[i, s] * (rules["broken_share"] if holding.broken or safe else 1)
                now = holding.shares * closes[i, s] / equity
                if holding.shares:
                    aim = min(target, now + rules["largest_add_per_week"])
                else:
                    aim = target  # the first purchase is made in one go
                trade = abs(target - now) >= rules["smallest_change"] - 1e-9 and not (safe and target > now)
                action = "KEEP" if not trade else "ADD" if target > now else "REDUCE"
                if trade:
                    why = "safety limit" if safe else "first purchase" if not holding.shares else "recovered" if recovered else "place changed"
                    orders[stock] = (aim, why)
                decisions.append((days[i], stock, action, now, target, holding.level if holding.shares else np.nan, holding.broken))
    return V4Result(
        equity=pd.DataFrame(history, columns=["date", "equity", "cash"]).set_index("date"),
        fills=pd.DataFrame(fills, columns=["date", "stock", "side", "shares", "price", "fees", "slippage", "reason"]),
        decisions=pd.DataFrame(decisions, columns=["date", "stock", "action", "now", "target", "level", "broken"]),
        holdings=held, events=events, worst_planned_loss=float(planned), safe=safe)


def equity_from_fills(result, data, start_capital):
    """Rebuilds the account value of every day from the list of fills and the closing prices alone."""
    days = result.equity.index
    signed = result.fills.assign(shares=result.fills["shares"].where(result.fills["side"] == "buy", -result.fills["shares"]))
    money = -(signed["shares"] * signed["price"] + signed["fees"])
    cash = start_capital + money.groupby(signed["date"]).sum().reindex(days, fill_value=0).cumsum()
    shares = signed.pivot_table(index="date", columns="stock", values="shares", aggfunc="sum").reindex(days).fillna(0).cumsum()
    return cash + (shares * data.close.ffill().loc[days, shares.columns]).sum(axis=1)


# Results ---------------------------------------------------------------------------------------
def compare(data, result, config, start, end):
    """V4 next to holding, holding with the same cash share, and the Nifty, with and without interest."""
    capital, equity, cash = float(config["places"]["start_capital"]), result.equity["equity"], result.equity["cash"]
    invested = float((1 - cash / equity).mean())
    left, value = equal_parts(data, config, start, end)
    held, days = value + left, value.index
    curves = {"strategy": equity, "buy_and_hold": held, "same_exposure": (1 - invested) * capital + invested * held,
              "nifty": nifty_growth(data, config, start, end)}
    idle = {"strategy": cash, "buy_and_hold": pd.Series(left, days), "nifty": pd.Series(0.0, days),
            "same_exposure": pd.Series((1 - invested) * capital + invested * left, days)}
    table, columns = {}, {}
    for name, curve in curves.items():
        pot = interest_pot(idle[name])
        table[name] = {"without_interest": curve_metrics(curve, capital), "with_interest": curve_metrics(curve + pot, capital)}
        columns[name], columns[f"{name}_with_interest"] = curve, curve + pot
    return table, pd.DataFrame(columns), invested


def judge(table):
    """The three checks of V4_PLAN.md for one period."""
    v4, held, mix = (table[name]["without_interest"] for name in ("strategy", "buy_and_hold", "same_exposure"))
    return {"earns at least 80% of holding": v4["total_return"] >= 0.8 * held["total_return"],
            "smaller largest fall than holding": v4["max_drawdown"] < held["max_drawdown"],
            "better Calmar than the same cash share": v4["calmar"] > mix["calmar"]}


@lru_cache(maxsize=4)
def prepared(period):
    config = load_config(FROZEN_V4)
    start, end, folder = PERIODS[period]
    data = load_dataset(end, folder, config)
    return config, data, build_v4_signals(data, config), start, end


def run_period_v4(period):
    config, data, signals, start, end = prepared(period)
    result = run_v4(data, signals, config, start, end)
    table, curves, invested = compare(data, result, config, start, end)
    years = period_returns(curves, config["places"]["start_capital"], "YE")
    rebuilt = equity_from_fills(result, data, config["places"]["start_capital"])
    fills = result.fills
    metrics = {"period": [start, end], "comparisons": table, "checks": judge(table), "average_invested": invested,
               "fills": len(fills), "fees": float(fills["fees"].sum()), "slippage": float(fills["slippage"].sum()),
               "levels_broken": int((fills["reason"] == "level broken, half sold").sum()),
               "targets": target_metrics(result.equity["equity"], config["risk"]),
               "years": {str(day.year): row[["strategy", "buy_and_hold", "nifty"]].to_dict() for day, row in years.iterrows()},
               "worst_gap_to_rebuilt_equity_rupees": float((rebuilt - result.equity["equity"]).abs().max()),
               "lowest_cash": float(result.equity["cash"].min())}
    return metrics, curves, result


# Proofs ----------------------------------------------------------------------------------------
def leak_check(task):
    """Cuts, and separately scrambles, everything after one day. Earlier decisions and values must not change."""
    from .proofs import scramble_after
    period, day, seed = task
    config, data, signals, start, end = prepared(period)
    full = run_v4(data, signals, config, start, end)
    cut = load_dataset(day, PERIODS[period][2], config)
    noisy = scramble_after(data, day, np.random.default_rng(seed))
    found = {}
    for name, other, last in (("cut", cut, day), ("scrambled", noisy, end)):
        result = run_v4(other, build_v4_signals(other, config), config, start, last)
        before = lambda table: table[table["date"] <= day].reset_index(drop=True)
        found[name] = not (before(full.decisions).equals(before(result.decisions))
                           and full.equity.loc[:day].equals(result.equity.loc[:day]))
    return {"period": period, "date": str(day.date()), **found}


def moved_signals(task):
    """V4 with its signals moved by a random number of days. If the real dates matter, V4 should beat these copies."""
    period, numbers = task
    config, data, signals, start, end = prepared(period)
    first, rows = data.days.searchsorted(pd.Timestamp(start)), []
    for number in numbers:
        shift = int(np.random.default_rng([config["proofs"]["seed"], number]).integers(60, len(data.days) - first - 60))

        def move(table):
            values = table.to_numpy().copy()
            values[first - 1:] = np.roll(values[first - 1:], shift, axis=0)
            return pd.DataFrame(values, table.index, table.columns) if values.ndim == 2 else pd.Series(values, table.index)
        copy = replace(signals, delivery=move(signals.delivery), dip=move(signals.dip), fear_high=move(signals.fear_high))
        metrics = curve_metrics(run_v4(data, copy, config, start, end).equity["equity"], config["places"]["start_capital"])
        rows.append((metrics["total_return"], metrics["max_drawdown"], metrics["calmar"]))
    return rows


def without_one_rule(task):
    """V4 with one of its rules switched off, to see what each rule adds. It chooses nothing."""
    period, name, changes = task
    config, data, signals, start, end = prepared(period)
    config = {**config, "places": {**config["places"], **changes}}
    result = run_v4(data, signals, config, start, end)
    m = curve_metrics(result.equity["equity"], config["places"]["start_capital"])
    return {"case": name, "period": period, **{key: m[key] for key in ("total_return", "max_drawdown", "calmar")},
            "costs": float(result.fills["fees"].sum() + result.fills["slippage"].sum())}


CASES = {"V4": {}, "no half sale when the level breaks": {"level_atr": 1000.0}, "no fear rule": {"fear_extra": 0.0},
         "no dip rule": {"dip_extra": 0.0}, "no delivery rule": {"delivery_extra": 0.0}}


def everything():
    """All V4 results. Returns them, so run.py can save and print them."""
    leak_days = []
    for period, count in (("2010-2015", 10), ("2016-2023", 14), ("2024-2026", 6)):
        config, data, _, start, end = prepared(period)
        days = data.days[(data.days >= start) & (data.days < end)]
        chosen = np.random.default_rng(config["proofs"]["seed"]).choice(days, count, replace=False)
        leak_days += [(period, pd.Timestamp(day), n) for n, day in enumerate(sorted(chosen))]
    chunks = [(period, range(n, config["proofs"]["random_strategies"], 16)) for period in PERIODS for n in range(16)]
    with ProcessPoolExecutor(8) as pool:
        runs, cases = pool.map(run_period_v4, PERIODS), pool.map(without_one_rule, [(p, n, c) for p in PERIODS for n, c in CASES.items()])
        leaks, copies = pool.map(leak_check, leak_days), pool.map(moved_signals, chunks)
        runs, cases, leaks = dict(zip(PERIODS, runs)), list(cases), list(leaks)
        moved = {period: [] for period in PERIODS}
        for (period, _), rows in zip(chunks, copies):
            moved[period] += rows
    luck = {}
    for period, rows in moved.items():
        table, ours = np.array(rows), runs[period][0]["comparisons"]["strategy"]["without_interest"]
        luck[period] = {"copies": len(table), "share_beaten_return": float((table[:, 0] < ours["total_return"]).mean()),
                        "share_beaten_drawdown": float((table[:, 1] > ours["max_drawdown"]).mean()),
                        "share_beaten_calmar": float((table[:, 2] < ours["calmar"]).mean()),
                        "middle_return": float(np.median(table[:, 0])), "middle_calmar": float(np.median(table[:, 2]))}
    return runs, {"without_one_rule": cases, "moved_signals": luck, "leak_test": leaks,
                  "leak_test_passed": not any(row["cut"] or row["scrambled"] for row in leaks)}
