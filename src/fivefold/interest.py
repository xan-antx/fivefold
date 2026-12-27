"""Change C: interest on idle cash. It is kept apart from trading and is never called skill."""
import pandas as pd

from .config import REPO_RATES

BELOW_REPO = 1.0  # percentage points: an ordinary investor earns less than the repo rate


def yearly_rate(days):
    """RBI repo rate minus 1 percentage point on each day, as a share. Uses only changes already made by that day."""
    table = pd.read_csv(REPO_RATES, parse_dates=["date"]).set_index("date")["repo_rate_percent"]
    known = table.reindex(table.index.union(days)).ffill().reindex(days)
    return (known - BELOW_REPO).clip(lower=0) / 100


def interest_pot(cash):
    """Interest earned so far on each day. Weekends count too, and the pot itself earns interest."""
    rates, pot, history = yearly_rate(cash.index), 0.0, [0.0]
    for before, day in zip(cash.index[:-1], cash.index[1:]):
        pot += (cash[before] + pot) * rates[before] * (day - before).days / 365
        history.append(pot)
    return pd.Series(history, index=cash.index)
