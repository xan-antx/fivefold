"""How much of a result is luck? Reruns the same rules with small changes that should not matter."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd

from .data import load_dataset
from .decision import build_signals
from .engine import run_backtest
from .metrics import summarise

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
KEEP = ["total_return", "yearly_return", "max_drawdown", "calmar", "trades", "average_invested", "fees", "slippage"]


def weekday_decisions(days, weekday):
    """True on the last session of each week that is not after the given weekday (0 is Monday)."""
    dates = pd.Series(days, index=days)[days.day_of_week <= weekday] if weekday < 4 else pd.Series(days, index=days)
    chosen = dates.groupby(dates.dt.to_period("W-SUN")).max()
    return pd.Series(days.isin(chosen), index=days)


@lru_cache(maxsize=4)
def data_until(end):
    return load_dataset(end)


def one_run(task):
    """task: name, config, period, weekday (or None), stock left out (or None)"""
    name, config, period, weekday, left_out = task
    start, end = config["periods"][period]
    data = data_until(end)
    signals = build_signals(data, config)
    if weekday is not None:
        signals.decide = weekday_decisions(data.days, weekday)
    if left_out:
        signals.own = signals.own.copy()
        signals.own[left_out] = 0  # never bought
    metrics = summarise(run_backtest(data, signals, config, start, end), config)
    return {"name": name, "period": period, "weekday": None if weekday is None else WEEKDAYS[weekday],
            "left_out": left_out, **{key: metrics[key] for key in KEEP}}


def sweep(configs, periods):
    """Every config on every period: five decision weekdays, and ten runs that each leave one stock out."""
    tasks = [(name, config, period, day, None) for name, config in configs.items() for period in periods for day in range(5)]
    tasks += [(name, config, period, 4, stock) for name, config in configs.items() for period in periods
              for stock in config["universe"]]
    with ProcessPoolExecutor(8) as pool:
        return pd.DataFrame(pool.map(one_run, tasks, chunksize=4))
