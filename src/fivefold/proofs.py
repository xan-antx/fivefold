"""Six proofs, all on 2016 to 2023. They ask: does it work, does it cheat, or was it luck?"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache

import numpy as np
import pandas as pd

from .config import FRESH, OLD, OLD_PERIOD, RAW, ROOT, changed, load_config
from .costs import buy_fees, buy_price, sell_fees, sell_price
from .data import check_data, load_dataset
from .decision import build_signals, wants_sell
from .interest import interest_pot
from .engine import close_position, equity_from_trades, fill_stop, run_backtest, Position
from .metrics import curve_metrics, summarise
from .risk import position_size, raise_stop

SHORT = ["total_return", "yearly_return", "max_drawdown", "calmar", "trades", "win_rate"]


def study_config(version="v1", group="original", period="proofs"):
    """The settings of one study, for example ("v2", "fresh", "unseen"). periods.proofs is set to its dates."""
    config = load_config() if version == "v1" else load_config(ROOT / f"config_{version}_frozen.yaml")
    if group == "fresh":
        config["universe"] = config["fresh_universe"]
    config["periods"]["old"] = OLD_PERIOD
    config["periods"]["proofs"] = config["periods"][period]
    return config, {"fresh": FRESH, "old": OLD}.get(group, RAW)


@lru_cache(maxsize=4)
def baseline(*study):
    """The strategy on the study's period. Without arguments: V1 on 2016-2023. Cached, as many proofs need it."""
    config, folder = study_config(*study)
    start, end = config["periods"]["proofs"]
    data = load_dataset(end, folder, config)
    signals = build_signals(data, config)
    return config, data, signals, run_backtest(data, signals, config, start, end)


def rerun(config, late=False, study=()):
    _, data, _, _ = baseline(*study)
    signals = build_signals(data, config)
    if late:
        signals = signals.one_day_late()
    metrics = summarise(run_backtest(data, signals, config, *config["periods"]["proofs"]), config)
    return {key: metrics.get(key) for key in SHORT}


# 1. Factor removal -----------------------------------------------------------------------------
def factor_removal(*study):
    config, _, _, result = baseline(*study)
    everything = summarise(result, config)
    rows = [{"removed": "nothing", **{key: everything[key] for key in SHORT}}]
    for name in config["factors"]["active"]:
        others = [f for f in config["factors"]["active"] if f != name]
        row = rerun(changed(config, "factors", active=others), study=study)
        row["calmar_change"] = everything["calmar"] - row["calmar"]
        row["drawdown_change"] = everything["max_drawdown"] - row["max_drawdown"]
        row["helped_calmar"] = row["calmar_change"] > 0
        rows.append({"removed": name, **row})
    return rows


# 2. Leak test ----------------------------------------------------------------------------------
def scramble_after(data, day, rng):
    """Replaces everything after `day` with shuffled, badly distorted values."""
    def scramble(table):
        table = table.astype(float)
        later = table.index > day
        values = table[later].to_numpy(copy=True)
        rng.shuffle(values)
        table[later] = values * rng.uniform(0.3, 3.0, size=values.shape)
        return table
    return replace(data, **{name: scramble(getattr(data, name)) for name in vars(data)})


def differences(full_signals, full_result, signals, result, day):
    """Names of the outputs up to `day` that are not exactly the same."""
    found = []
    for name in full_signals.factors:
        if not full_signals.factors[name].vote.loc[:day].equals(signals.factors[name].vote.loc[:day]):
            found.append(f"{name} votes")
    names = ["score", "own", "atr", "nifty_streak"] + [n for n in ("decide", "size") if getattr(full_signals, n) is not None]
    for name in names:
        if not getattr(full_signals, name).loc[:day].equals(getattr(signals, name).loc[:day]):
            found.append(name)
    before, after = full_result.decisions, result.decisions
    if not before[before["date"] <= day].equals(after[after["date"] <= day]):
        found.append("decisions")
    if not full_result.equity.loc[:day].equals(result.equity.loc[:day]):
        found.append("equity")
    return found


def leak_check_one_day(task):
    day, seed, *study = task
    config, data, signals, result = baseline(*study)
    start, end = config["periods"]["proofs"]
    cut = load_dataset(day, study_config(*study)[1], config)
    cut_signals = build_signals(cut, config)
    cut_result = run_backtest(cut, cut_signals, config, start, day)
    noisy = scramble_after(data, day, np.random.default_rng(seed))
    noisy_signals = build_signals(noisy, config)
    noisy_result = run_backtest(noisy, noisy_signals, config, start, end)
    return {"date": str(day.date()),
            "cut": differences(signals, result, cut_signals, cut_result, day),
            "scrambled": differences(signals, result, noisy_signals, noisy_result, day)}


def leak_test(pool, *study):
    config, data, _, _ = baseline(*study)
    start, end = config["periods"]["proofs"]
    days = data.days[(data.days >= start) & (data.days < end)]
    rng = np.random.default_rng(config["proofs"]["seed"])
    chosen = sorted(rng.choice(days, config["proofs"]["leak_dates"], replace=False))
    rows = list(pool.map(leak_check_one_day, [(pd.Timestamp(d), n, *study) for n, d in enumerate(chosen)]))
    return {"passed": not any(row["cut"] or row["scrambled"] for row in rows), "dates": rows}


# 3. Luck test ----------------------------------------------------------------------------------
def random_schedule(holding_times, first, last, stocks, max_positions, rng):
    """Random stocks and entry days, with the same holding times as our own trades."""
    held = np.zeros(last + 2, dtype=int)
    busy = np.zeros((last + 2, stocks), dtype=bool)
    schedule = []
    for length in sorted(holding_times, reverse=True):  # long ones first, while there is still room
        for _ in range(2000):
            entry = int(rng.integers(first, last - length + 1))
            stock = int(rng.integers(stocks))
            days = slice(entry, entry + length + 1)
            if held[days].max() < max_positions and not busy[days, stock].any():
                held[days] += 1
                busy[days, stock] = True
                schedule.append((entry, entry + length, stock))
                break
    return schedule


def run_schedule(schedule, sizes, opens, closes, atr, first, last, config):
    """Trades a fixed list of (entry day, exit day, stock) with our own sizes and costs. Returns equity, cash, trades."""
    costs, cash = config["costs"], float(config["risk"]["start_capital"])
    entries, exits, shares, curve, cash_curve = {}, {}, {}, [], []
    for (entry, leave, stock), size in zip(schedule, sizes):
        entries.setdefault(entry, []).append((stock, size))
        exits.setdefault(leave, []).append(stock)
    equity, done = cash, 0
    for i in range(first, last + 1):
        for stock in exits.get(i, []):
            count = shares.pop(stock, 0)
            if count:
                price = sell_price(opens[i, stock], costs)
                cash += count * price - sell_fees(count * price, costs)
        for stock, size in entries.get(i, []):
            price = buy_price(opens[i, stock], costs)
            count = int(position_size(equity, price, atr[i - 1, stock], cash, config) * size)
            if count:
                cash -= count * price + buy_fees(count * price, costs)
                shares[stock] = count
                done += 1
        equity = cash + sum(count * closes[i, stock] for stock, count in shares.items())
        curve.append(equity)
        cash_curve.append(cash)
    return curve, cash_curve, done


def random_strategies(task):
    """One worker's share of the random strategies."""
    numbers, study = task
    config, data, signals, result = baseline(*study)
    start, end = config["periods"]["proofs"]
    # New buys were full or half size. Random trades draw from the same mix. In V1 all are full.
    our_sizes = [1.0] if signals.size is None else list(signals.size.loc[result.trades["signal_date"]])
    first = data.days.searchsorted(pd.Timestamp(start))
    last = data.days.searchsorted(pd.Timestamp(end), side="right") - 1
    opens, closes = data.open.ffill().to_numpy(), data.close.ffill().to_numpy()
    atr, times = signals.atr.to_numpy(), list(result.trades["sessions_held"].clip(lower=1))
    rows = []
    for number in numbers:
        rng = np.random.default_rng([config["proofs"]["seed"], number])
        schedule = random_schedule(times, first, last, opens.shape[1], config["risk"]["max_positions"], rng)
        sizes = np.random.default_rng([config["proofs"]["seed"], number, 1]).choice(our_sizes, len(schedule))
        curve, cash, done = run_schedule(schedule, sizes, opens, closes, atr, first, last, config)
        days, capital = data.days[first:last + 1], config["risk"]["start_capital"]
        metrics = curve_metrics(pd.Series(curve, index=days), capital)
        row = {**{key: metrics[key] for key in SHORT[:4]}, "trades": done, "cash_share": float(np.mean(np.divide(cash, curve)))}
        if study:
            pot = interest_pot(pd.Series(cash, index=days))
            row["interest"] = curve_metrics(pd.Series(curve, index=days) + pot, capital)
        rows.append(row)
    return rows


def luck_test(pool, workers, *study):
    config, _, _, result = baseline(*study)
    count = config["proofs"]["random_strategies"]
    chunks = [(range(n, count, workers * 4), study) for n in range(workers * 4)]
    table = pd.DataFrame([row for rows in pool.map(random_strategies, chunks) for row in rows])
    ours = summarise(result, config)
    answer = {
        "strategies": len(table),
        "our_trades": ours["trades"],
        "average_random_trades": float(table["trades"].mean()),
        "ours": {key: ours[key] for key in SHORT[:4]},
        "random_median": {key: float(table[key].median()) for key in SHORT[:4]},
        # Percentile: the share of random strategies that did worse than ours.
        "percentile": {
            "total_return": float((table["total_return"] < ours["total_return"]).mean()),
            "max_drawdown": float((table["max_drawdown"] > ours["max_drawdown"]).mean()),
            "calmar": float((table["calmar"] < ours["calmar"]).mean()),
        },
        "random_returns": table["total_return"].round(4).tolist(),
        "random_calmars": table["calmar"].round(4).tolist(),
    }
    if study:  # V2 studies also compare with interest on idle cash, for both sides
        equity, cash = result.equity["equity"], result.equity["cash"]
        with_pot = curve_metrics(equity + interest_pot(cash), config["risk"]["start_capital"])
        random = pd.DataFrame(list(table["interest"]))
        answer["random_average_invested"] = float(1 - table["cash_share"].mean())
        answer["our_average_invested"] = ours["average_invested"]
        answer["with_interest"] = {
            "ours": {key: with_pot[key] for key in SHORT[:4]},
            "random_median": {key: float(random[key].median()) for key in SHORT[:4]},
            "percentile": {"total_return": float((random["total_return"] < with_pot["total_return"]).mean()),
                           "max_drawdown": float((random["max_drawdown"] > with_pot["max_drawdown"]).mean()),
                           "calmar": float((random["calmar"] < with_pot["calmar"]).mean())}}
    return answer


# 4. Cost stress --------------------------------------------------------------------------------
def cost_stress(*study):
    config = baseline(*study)[0]
    rows = [{"case": f"costs x{n}", **rerun(changed(config, "costs", multiplier=n), study=study)} for n in (1, 2, 3)]
    return rows + [{"case": "signals acted on one day late", **rerun(config, late=True, study=study)}]


# 5. Refused trades -----------------------------------------------------------------------------
def follow_trade(data, signals, config, stock, signal_index, last):
    """What one trade would have made alone, with the normal stop and sell rules but no account limits."""
    s, entry = data.close.columns.get_loc(stock), signal_index + 1
    if entry > last:
        return None
    column = lambda table: table.iloc[:, s].to_numpy()
    opens, lows, closes = column(data.open), column(data.low), column(data.close)
    atr, score, own = column(signals.atr), column(signals.score), column(signals.own)
    may_decide = np.ones(len(data.days), bool) if signals.decide is None else signals.decide.to_numpy()
    risk, costs, capital = config["risk"], config["costs"], float(config["risk"]["start_capital"])
    price = buy_price(opens[entry], costs)
    shares = position_size(capital, price, atr[signal_index], capital, config)
    if not shares:
        return None
    stop = price - risk["stop_atr"] * atr[signal_index]
    p = Position(stock, shares, data.days[signal_index], data.days[entry], entry, price,
                 buy_fees(shares * price, costs), stop, stop, 0.0, capital, 0.0)
    for i in range(entry, last + 1):
        if i > entry and may_decide[i - 1] and wants_sell(score[i - 1], config["decision"], own[i - 1]):
            return close_position(p, i, data.days[i], opens[i], "sell signal", costs)
        hit = fill_stop(p.stop, opens[i], lows[i])
        if hit is not None:
            return close_position(p, i, data.days[i], hit, "stop", costs)
        p.highest_close = max(p.highest_close, closes[i])
        p.stop = raise_stop(p.stop, p.highest_close, atr[i], risk["stop_atr"])
    return close_position(p, last, data.days[last], closes[last], "open at end", costs)


def average_outcome(trades):
    returns = pd.Series([t["return"] for t in trades if t])
    if returns.empty:
        return {"trades": 0}
    return {"trades": len(returns), "average_return": float(returns.mean()),
            "win_rate": float((returns > 0).mean())}


def refused_trades(*study):
    """A stock refused at many decisions in a row counts once, on the first day."""
    config, data, signals, result = baseline(*study)
    last = data.days.searchsorted(pd.Timestamp(config["periods"]["proofs"][1]), side="right") - 1
    refused = result.refusals.assign(index=data.days.get_indexer(result.refusals["date"]))
    refused = refused.sort_values(["stock", "index"])
    # Number the decision days 1, 2, 3... so that "in a row" also works for weekly decisions.
    number = pd.Series(1, data.days) if signals.decide is None else signals.decide.astype(int)
    turn = number.cumsum().loc[refused["date"]].to_numpy()
    turn = pd.Series(turn, index=refused.index)
    new = (refused["stock"] != refused["stock"].shift()) | (turn != turn.shift() + 1)
    refused = refused[new]
    outcome = {i: follow_trade(data, signals, config, r["stock"], r["index"], last) for i, r in refused.iterrows()}
    taken = [follow_trade(data, signals, config, t["stock"], data.days.get_loc(t["signal_date"]), last)
             for _, t in result.trades.iterrows()]
    rows = [{"group": "refused: " + reason, **average_outcome([outcome[i] for i in group.index])}
            for reason, group in refused.groupby("reason")]
    return {"refused_days": len(result.refusals),
            "rows": [{"group": "taken by the strategy, same exit rules", **average_outcome(taken)},
                     {"group": "all refused", **average_outcome(list(outcome.values()))}] + rows}


# 6. Data and trade-log checks ------------------------------------------------------------------
def check_trade_log(data, result, config):
    """Recomputes facts about the trade log straight from the price tables."""
    trades, costs, risk = result.trades, config["costs"], config["risk"]
    gap = abs(equity_from_trades(trades, risk["start_capital"]) - result.equity["equity"].iloc[-1])
    opens = pd.Series([data.open.at[t.entry_date, t.stock] for t in trades.itertuples()])
    lows = pd.Series([data.low.at[t.exit_date, t.stock] for t in trades.itertuples()])
    signal, entry = data.days.get_indexer(trades["signal_date"]), data.days.get_indexer(trades["entry_date"])
    stopped = trades["exit_reason"] == "stop"
    weight = trades["shares"] * trades["entry_price"] / trades["equity_at_entry"]
    planned = trades["shares"] * (trades["entry_price"] - trades["first_stop"]) / trades["equity_at_entry"]
    checks = {
        "Final equity rebuilt from the trade log is within 1 rupee": gap < 1,
        "Every entry is at the next session's open plus slippage":
            bool((entry == signal + 1).all() and np.allclose(trades["entry_price"], opens.map(lambda p: buy_price(p, costs)))),
        "Every stop sale is at or below the stop":
            bool((trades["exit_price"] <= trades["last_stop"])[stopped].all()),
        "The price really touched the stop on every stop sale":
            bool((lows <= trades["last_stop"] + 1e-6)[stopped].all()),
        "Cash is never negative": bool(result.equity["cash"].min() >= 0),
        "Never more than the maximum number of stocks":
            bool(result.equity["positions"].max() <= risk["max_positions"]),
        "No position above the weight limit at entry": bool((weight <= risk["max_weight"] + 1e-9).all()),
        "No planned loss above the risk limit": bool((planned <= risk["risk_per_trade"] + 1e-9).all()),
    }
    return [{"check": name, "status": "pass" if ok else "fail"} for name, ok in checks.items()], float(gap)


def data_and_log_checks(*study):
    config, data, _, result = baseline(*study)
    rows, gap = check_trade_log(data, result, config)
    return {"passed": all(row["status"] == "pass" for row in rows), "equity_gap_rupees": gap,
            "trade_log": rows, "data": check_data(study_config(*study)[1], config)}


def run_all_proofs(*study, workers=8):
    """The proofs do not depend on each other, so they run at the same time."""
    with ProcessPoolExecutor(workers) as pool:
        others = {"factor_removal": pool.submit(factor_removal, *study), "cost_stress": pool.submit(cost_stress, *study),
                  "refused_trades": pool.submit(refused_trades, *study), "checks": pool.submit(data_and_log_checks, *study)}
        leak, luck = leak_test(pool, *study), luck_test(pool, workers, *study)
        done = {name: task.result() for name, task in others.items()}
    return {"factor_removal": done["factor_removal"], "leak_test": leak, "luck_test": luck,
            "cost_stress": done["cost_stress"], "refused_trades": done["refused_trades"], "checks": done["checks"]}
