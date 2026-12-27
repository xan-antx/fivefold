"""Walks through history one day at a time: trade at the open, check stops, then decide after the close."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .costs import buy_fee_rate, buy_fees, buy_price, fixed_fee, sell_fees, sell_price
from .decision import best_first, wants_buy, wants_sell
from .risk import AccountLimits, position_size, raise_stop


@dataclass
class Position:
    stock: str
    shares: int
    signal_date: object
    entry_date: object
    entry_index: int
    entry_price: float
    entry_fees: float
    first_stop: float
    stop: float
    highest_close: float
    equity_at_entry: float
    slippage: float


@dataclass
class Result:
    equity: pd.DataFrame     # one row per day: equity, cash, number of positions
    trades: pd.DataFrame
    refusals: pd.DataFrame   # buys the rules asked for but the limits blocked
    decisions: pd.DataFrame  # one row per stock per day
    events: pd.DataFrame     # days on which an account limit started or ended
    positions: dict = field(default_factory=dict)


def fill_stop(stop, day_open, low):
    """The price at which a stop sells, before slippage, or None if it was not touched."""
    if low <= stop:
        return min(stop, day_open)  # an overnight fall can open below the stop
    return None


def close_position(p, index, day, market_price, reason, costs):
    """Turns a position into one row of the trade log."""
    if reason == "open at end":  # valued at the last close, not really sold
        price, fees, slippage = market_price, 0.0, 0.0
    else:
        price = sell_price(market_price, costs)
        fees, slippage = sell_fees(p.shares * price, costs), p.shares * (market_price - price)
    profit = p.shares * (price - p.entry_price) - p.entry_fees - fees
    return {
        "stock": p.stock, "signal_date": p.signal_date, "entry_date": p.entry_date,
        "entry_price": p.entry_price, "shares": p.shares, "first_stop": p.first_stop,
        "exit_date": day, "exit_price": price, "exit_reason": reason, "last_stop": p.stop,
        "entry_fees": p.entry_fees, "exit_fees": fees, "slippage": p.slippage + slippage,
        "profit": profit, "return": profit / (p.shares * p.entry_price),
        "planned_loss": p.shares * (p.entry_price - p.first_stop), "equity_at_entry": p.equity_at_entry,
        "sessions_held": index - p.entry_index,
    }


def run_backtest(data, signals, config, start, end):
    risk, costs, rules = config["risk"], config["costs"], config["decision"]
    stocks, days = list(data.close.columns), data.days
    opens, lows = data.open.to_numpy(), data.low.to_numpy()
    closes = data.close.ffill().to_numpy()  # a stock that did not trade keeps its last price
    score, own = signals.score.to_numpy(), signals.own.to_numpy()
    strength, atr = signals.strength.to_numpy(), signals.atr.to_numpy()
    streak = signals.nifty_streak.to_numpy()
    may_decide = np.ones(len(days), bool) if signals.decide is None else signals.decide.to_numpy()
    size = np.ones(len(days)) if signals.size is None else signals.size.to_numpy()

    first = days.searchsorted(pd.Timestamp(start))
    last = days.searchsorted(pd.Timestamp(end), side="right") - 1
    cash = equity = float(risk["start_capital"])
    limits = AccountLimits(risk, month_start_equity=equity, peak=equity)
    positions, buys, sells, blocked_until = {}, [], [], {}
    trades, refusals, decisions, history, events = [], [], [], [], []

    def leave(stock, index, market_price, reason):
        nonlocal cash
        trade = close_position(positions.pop(stock), index, days[index], market_price, reason, costs)
        cash += trade["shares"] * trade["exit_price"] - trade["exit_fees"]
        trades.append(trade)

    # Begin one day early: that close only gives orders for the first open of the period.
    for i in range(first - 1, last + 1):
        day = days[i]
        if i >= first:
            limits.start_day(day)
            # 1. At the open: yesterday's orders. Sales come first, so their cash can be used.
            for stock, reason in sells:
                price = opens[i, stocks.index(stock)]
                if stock in positions and not np.isnan(price):
                    leave(stock, i, price, reason)
            for stock in buys:
                s = stocks.index(stock)
                if np.isnan(opens[i, s]):
                    continue
                price = buy_price(opens[i, s], costs)
                shares = int(position_size(equity, price, atr[i - 1, s], cash, config) * size[i - 1])
                if shares == 0:
                    refusals.append((days[i - 1], stock, "not enough cash for one share"))
                    continue
                fees = buy_fees(shares * price, costs)
                cash -= shares * price + fees
                stop = price - limits.stop_atr * atr[i - 1, s]
                positions[stock] = Position(stock, shares, days[i - 1], day, i, price, fees, stop, stop, 0.0,
                                            equity, shares * (price - opens[i, s]))

            # 2. During the day: stops that were known before today, or set at today's open.
            for stock in list(positions):
                s = stocks.index(stock)
                price = fill_stop(positions[stock].stop, opens[i, s], lows[i, s])
                if price is not None:
                    leave(stock, i, price, "stop")
                    blocked_until[stock] = i + risk["cooldown_sessions"]

            # 3. After the close: value the account, update the limits, then raise the stops.
            equity = cash + sum(p.shares * closes[i, stocks.index(p.stock)] for p in positions.values())
            history.append((day, equity, cash, len(positions)))
            events += [(day, name) for name in limits.update(day, equity, streak[i])]
            for p in positions.values():
                s = stocks.index(p.stock)
                p.highest_close = max(p.highest_close, closes[i, s])
                p.stop = raise_stop(p.stop, p.highest_close, atr[i, s], limits.stop_atr)

        # 4. Still after the close: decide what to do at the next open.
        def sell_wish(stock):
            s = stocks.index(stock)
            return may_decide[i] and wants_sell(score[i, s], rules, own[i, s])

        sells = [(stock, "account pause" if limits.paused else "sell signal") for stock in positions
                 if limits.paused or sell_wish(stock)]
        leaving = {stock for stock, _ in sells}
        wanted = [(stock, score[i, s], strength[i, s]) for s, stock in enumerate(stocks)
                  if may_decide[i] and stock not in positions and wants_buy(score[i, s], own[i, s], rules)]
        free_places = risk["max_positions"] - len(positions) + len(sells)
        buys, notes = [], {}
        for stock, _, _ in best_first(wanted):
            problem = limits.why_no_buying()
            if not problem and size[i] == 0:
                problem = "fear and public panic are both high"
            if not problem and i < blocked_until.get(stock, -1):
                problem = "waiting after a stop-out"
            if not problem and len(buys) >= free_places:
                problem = "already holding the maximum number of stocks"
            if problem:
                notes[stock] = problem
                refusals.append((day, stock, problem))
            else:
                buys.append(stock)
        for s, stock in enumerate(stocks):
            action = ("SELL" if stock in leaving else "HOLD" if stock in positions
                      else "BUY" if stock in buys else "STAY OUT")
            decisions.append((day, stock, action, score[i, s], notes.get(stock, "")))

    final_positions = dict(positions)
    trades += [close_position(p, last, days[last], closes[last, stocks.index(p.stock)], "open at end", costs)
               for p in positions.values()]
    return Result(
        equity=pd.DataFrame(history, columns=["date", "equity", "cash", "positions"]).set_index("date"),
        trades=pd.DataFrame(trades),
        refusals=pd.DataFrame(refusals, columns=["date", "stock", "reason"]),
        decisions=pd.DataFrame(decisions, columns=["date", "stock", "action", "score", "note"]),
        events=pd.DataFrame(events, columns=["date", "event"]),
        positions=final_positions,
    )


def equity_from_trades(trades, start_capital):
    """Rebuilds the final equity from the trade log alone. It must match the daily loop."""
    if trades.empty:
        return start_capital
    moved = trades["shares"] * (trades["exit_price"] - trades["entry_price"])
    return start_capital + (moved - trades["entry_fees"] - trades["exit_fees"]).sum()


def equal_parts(data, config, start, end):
    """Buys the same 10 stocks in equal parts at the first open. Returns the leftover cash and the daily value."""
    costs, capital = config["costs"], float(config["risk"]["start_capital"])
    window = slice(pd.Timestamp(start), pd.Timestamp(end))
    opens, closes = data.open.loc[window], data.close.ffill().loc[window]
    budget = capital / len(closes.columns)
    cash, value = capital, 0.0
    for stock in closes.columns:
        price = buy_price(opens[stock].iloc[0], costs)
        shares = int((budget - fixed_fee(costs)) / (price * (1 + buy_fee_rate(costs))))
        cash -= shares * price + buy_fees(shares * price, costs)
        value = value + shares * closes[stock]
    return cash, value


def buy_and_hold(data, config, start, end):
    """Comparison (a): the same 10 stocks in equal parts, bought at the first open and kept."""
    cash, value = equal_parts(data, config, start, end)
    return (value + cash).rename("equity")


def nifty_growth(data, config, start, end):
    """Comparison (b): the Nifty 50 index itself, without dividends or costs."""
    nifty = data.nifty.loc[pd.Timestamp(start):pd.Timestamp(end)]
    return (config["risk"]["start_capital"] * nifty["close"].ffill() / nifty["open"].dropna().iloc[0]).rename("equity")
