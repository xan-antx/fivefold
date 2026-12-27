"""Standard indicators. Each value uses only that day and earlier days."""
import numpy as np
import pandas as pd


def ema(prices, days):
    """Exponential moving average: an average that gives recent days more weight."""
    return prices.ewm(span=days, adjust=False, min_periods=days).mean()


def wilder_average(values, days):
    return values.ewm(alpha=1 / days, adjust=False, min_periods=days).mean()


def rsi(close, days):
    """Relative Strength Index, 0 to 100. High means the price rose fast recently."""
    change = close.diff()
    gain = wilder_average(change.clip(lower=0), days)
    loss = wilder_average(-change.clip(upper=0), days)
    return 100 * gain / (gain + loss)


def atr(high, low, close, days):
    """Average True Range: how many rupees a stock usually moves in a day."""
    before = close.shift(1)
    # fmax ignores the missing "yesterday" on the very first day
    true_range = np.fmax(high - low, np.fmax((high - before).abs(), (low - before).abs()))
    return wilder_average(true_range, days)


def volume_balance(close, volume, days):
    """-1 to +1. Above zero means more volume traded on up days than on down days."""
    signed = np.sign(close.diff()) * volume
    return signed.rolling(days).sum() / volume.rolling(days).sum()


def percentile(values, days):
    """Where today's value ranks among the last `days` values, today included. 1.0 is the highest."""
    return values.rolling(days).rank(pct=True)


def z_score(values, days):
    """How many standard deviations a value is from the average of the `days` before it."""
    earlier = values.shift(1).rolling(days)
    return (values - earlier.mean()) / earlier.std().replace(0, np.nan)


def sessions_in_a_row(condition):
    """Counts how many days in a row a condition has been true."""
    groups = (~condition).cumsum()
    return condition.astype(int).groupby(groups).cumsum()
