"""The five factors. Each one votes +1, 0 or -1 per stock per day, with a value and a reason."""
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from . import indicators as ind


@dataclass
class Factor:
    name: str
    vote: pd.DataFrame       # +1, 0 or -1
    value: pd.DataFrame      # the main raw number behind the vote; empty when data is missing
    explain: Callable        # turns the day's numbers into a sentence
    details: dict = field(default_factory=dict)

    def reason(self, day, stock):
        if pd.isna(self.value.at[day, stock]):
            return f"{self.name}: missing data, so it does not vote."
        numbers = {key: table.at[day, stock] for key, table in self.details.items()}
        return self.explain(self.vote.at[day, stock], self.value.at[day, stock], **numbers)


# Computers store 1.05 - 1 as 0.0500000000000000444. Rounding makes the thresholds exact.
DECIMALS = 10


def make_votes(plus, minus):
    """Missing numbers compare as False, so missing data becomes a vote of 0."""
    return plus.astype(int) - minus.astype(int)


def for_every_stock(series, like):
    """Copies one market-wide series into a column for each stock."""
    return pd.DataFrame({stock: series for stock in like.columns}, index=like.index)


# 1. Trend with volume -------------------------------------------------------------------------
def trend(data, settings):
    slow, fast = ind.ema(data.close, settings["slow_ema"]), ind.ema(data.close, settings["fast_ema"])
    balance = ind.volume_balance(data.close, data.volume, settings["volume_days"])
    rsi = ind.rsi(data.close, settings["rsi_days"])
    up = (data.close > slow) & (fast > slow) & (balance > 0)
    down = (data.close < slow) & (fast < slow) & (balance < 0)
    known = slow.notna() & balance.notna() & rsi.notna() & data.close.notna()
    if settings.get("steady"):  # V3: only the two averages count, because volume and RSI flip too often
        up, down = (data.close > slow) & (fast > slow), (data.close < slow) & (fast < slow)
        vote = make_votes(up & known, down & known)
    else:
        vote = make_votes(up & (rsi <= settings["rsi_max"]) & known, down & known)
    gap = (data.close / slow - 1).where(known)
    details = {"above": data.close > slow, "cross": fast > slow, "balance": balance, "rsi": rsi}
    return Factor("Trend", vote, gap, explain_steady_trend if settings.get("steady") else explain_trend, details)


def explain_trend(vote, value, above, cross, balance, rsi):
    side = "above" if value > 0 else "below"
    base = f"price is {abs(value):.1%} {side} its 200-day average"
    volume = "volume favours up days" if balance > 0 else "volume favours down days"
    if vote == 1:
        return f"Uptrend: {base}, the 50-day average is above the 200-day, and {volume}."
    if vote == -1:
        return f"Downtrend: {base}, the 50-day average is below the 200-day, and {volume}."
    if above and cross and balance > 0:
        return f"Uptrend, but it rose too fast (RSI {rsi:.0f}), so the vote is cancelled."
    return f"Trend is mixed: {base}, and {volume}."


def explain_steady_trend(vote, value, above, cross, balance, rsi):
    price = f"price is {abs(value):.1%} {'above' if value > 0 else 'below'} its 200-day average"
    average = f"the 50-day average is {'above' if cross else 'not above'} the 200-day"
    word = {1: "Uptrend", -1: "Downtrend", 0: "Trend is mixed"}[int(vote)]
    return f"{word}: {price}, and {average}."


# 2. Relative strength -------------------------------------------------------------------------
def strength(data, settings):
    days, margin = settings["lookback"], settings["margin"]
    own = data.close / data.close.shift(days) - 1
    market = data.nifty["close"] / data.nifty["close"].shift(days) - 1
    lead = own.sub(market, axis=0).round(DECIMALS)
    return Factor("Relative strength", make_votes(lead > margin, lead < -margin), lead, explain_strength)


def explain_strength(vote, value):
    if vote == 1:
        return f"It beat the Nifty by {value * 100:.1f} points over 6 months."
    if vote == -1:
        return f"It lagged the Nifty by {-value * 100:.1f} points over 6 months."
    return f"It moved about as much as the Nifty over 6 months ({value * 100:+.1f} points)."


# 3. Delivery conviction -----------------------------------------------------------------------
def delivery(data, settings):
    short, long = settings["short_days"], settings["long_days"]
    ratio = (data.delivery.rolling(short).mean() / data.delivery.rolling(long).mean()).round(DECIMALS)
    move = data.close / data.close.shift(short) - 1
    high = ratio >= settings["min_ratio"]
    return Factor("Delivery", make_votes(high & (move > 0), high & (move < 0)), ratio.where(move.notna()),
                  explain_delivery, {"move": move})


def explain_delivery(vote, value, move):
    if vote == 1:
        return f"Delivery is {value:.2f} times normal while the price rose {move:.1%}: buyers are keeping shares."
    if vote == -1:
        return f"Delivery is {value:.2f} times normal while the price fell {-move:.1%}: holders are really selling."
    return f"Delivery is normal ({value:.2f} times its average), so it does not vote."


# 4. Fear --------------------------------------------------------------------------------------
def fear(data, settings):
    rank = ind.percentile(data.vix, settings["lookback"]).round(DECIMALS)
    rank = for_every_stock(rank.reindex(data.days), data.close)
    return Factor("Fear", make_votes(rank < settings["calm_below"], rank > settings["fear_above"]),
                  rank, explain_fear)


def explain_fear(vote, value):
    place = f"India VIX is higher than on {value:.0%} of days in the past year"
    if vote == 1:
        return f"Market fear is low: {place}."
    if vote == -1:
        return f"Market fear is high: {place}."
    return f"Market fear is ordinary: {place}."


# 5. Crowd Panic -------------------------------------------------------------------------------
def panic(data, settings):
    z = ind.z_score(np.log1p(data.views), settings["lookback"]).round(DECIMALS)
    # The count for a day is published later, so a decision may only use older days.
    z.index = z.index + pd.Timedelta(days=settings["delay_days"])
    z = for_every_stock(z.reindex(data.days), data.close)
    return Factor("Crowd Panic", make_votes(z <= settings["calm_z"], z >= settings["spike_z"]), z, explain_panic)


def explain_panic(vote, value):
    if vote == 1:
        return f"No public panic: crash-related Wikipedia reading is at or below normal (z {value:+.1f})."
    if vote == -1:
        return f"Public panic: crash-related Wikipedia reading has spiked (z {value:+.1f})."
    return f"Crash-related Wikipedia reading is a little above normal (z {value:+.1f}), so it does not vote."


ALL = {"trend": trend, "strength": strength, "delivery": delivery, "fear": fear, "panic": panic}


def compute_factors(data, config):
    return {name: function(data, config["factors"][name]) for name, function in ALL.items()}


def vote_summary(factors, start, end):
    """How often each factor votes +1, 0 and -1, and how often it has no data."""
    rows = []
    for name, factor in factors.items():
        votes = factor.vote.loc[start:end]
        rows.append({"factor": name, **{f"votes {v:+d}" if v else "votes 0": float((votes == v).mean().mean())
                                        for v in (1, 0, -1)},
                     "missing": float(factor.value.loc[start:end].isna().mean().mean())})
    return pd.DataFrame(rows).set_index("factor")


def vote_overlap(factors, start, end):
    """Correlation between votes: 1 means two factors always agree, 0 means unrelated."""
    return pd.DataFrame({name: f.vote.loc[start:end].stack() for name, f in factors.items()}).corr()
