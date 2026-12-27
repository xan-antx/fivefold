"""Small made-up markets, so every expected number can be worked out by hand."""
import pandas as pd

from fivefold.config import changed, load_config
from fivefold.data import Dataset
from fivefold.decision import Signals

NO_COSTS = dict(stt=0, stamp_duty=0, exchange_fee=0, brokerage=0, gst=0, slippage=0)


def paper_config(**risk):
    """The paper calculations in the tests use a stop of 2 x ATR, whatever config.yaml says."""
    return changed(load_config(), "risk", **{"stop_atr": 2.0, **risk})


def config_without_costs(**risk):
    return changed(paper_config(**risk), "costs", **NO_COSTS)


def flat_market(days=30, stocks=("AAA",), price=100.0, start="2020-01-01"):
    """Every stock opens, trades and closes at the same price every day."""
    dates = pd.bdate_range(start, periods=days, name="date")

    def table(value):
        return pd.DataFrame(float(value), index=dates, columns=list(stocks))

    return Dataset(open=table(price), high=table(price), low=table(price), close=table(price),
                   volume=table(1000), delivery=table(50),
                   nifty=pd.DataFrame(100.0, index=dates, columns=["open", "high", "low", "close"]),
                   vix=pd.Series(15.0, index=dates),
                   views=pd.Series(1000.0, index=pd.date_range(dates[0] - pd.Timedelta(days=100), dates[-1])))


def set_bar(data, day, stock, open, high, low, close):
    for name, value in dict(open=open, high=high, low=low, close=close).items():
        getattr(data, name).loc[data.days[day], stock] = float(value)


def hand_signals(data, atr=2.0, nifty_streak=0):
    """Signals that say nothing until a test sets a score."""
    empty = pd.DataFrame(0.0, index=data.days, columns=data.close.columns)
    return Signals(factors={}, score=empty.copy(), own=empty.copy() + 1, strength=empty.copy(),
                   atr=empty.copy() + atr, nifty_streak=pd.Series(nifty_streak, index=data.days))


def day_range(data, first=1):
    """The period used by engine tests: it starts on day 1, so day 0 can give the first order."""
    return data.days[first], data.days[-1]
