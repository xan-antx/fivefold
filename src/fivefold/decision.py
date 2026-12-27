"""Turns the five votes into one score, and the score into buy or sell wishes."""
from dataclasses import dataclass, replace

import pandas as pd

from . import indicators as ind
from .config import WEEK_ENDS
from .factors import compute_factors

ROUNDING = 1e-9  # so that 0.4 always counts as "at least 0.4"


@dataclass
class Signals:
    factors: dict            # name -> Factor
    score: pd.DataFrame      # average vote, -1 to +1
    own: pd.DataFrame        # sum of the stock's own votes
    strength: pd.DataFrame   # relative strength, used to break ties
    atr: pd.DataFrame
    nifty_streak: pd.Series  # sessions in a row that the Nifty closed above its long average
    decide: pd.Series = None  # V2: True on the days when we may give orders. None means every day
    size: pd.Series = None    # V2: share of the normal size for new buys. None means always full

    def one_day_late(self):
        """The same signals, each noticed one session later. Used by the cost stress proof."""
        late = replace(self, score=self.score.shift(1), own=self.own.shift(1), strength=self.strength.shift(1))
        if self.decide is not None:
            late.decide = self.decide.shift(1, fill_value=False)
        if self.size is not None:
            late.size = self.size.shift(1, fill_value=1.0)
        return late


def week_end_days(days):
    """True on the last session of each week. NSE publishes its holidays ahead, so this is known in advance."""
    listed = pd.read_csv(WEEK_ENDS, parse_dates=["date"])["date"]
    after_list = (days > listed.max()) & (days.day_of_week == 4)  # beyond the list we assume Friday
    return pd.Series(days.isin(listed) | after_list, index=days)


def size_from_market(factors, active, sizes):
    """V2: Fear and Crowd Panic only set the size. `sizes` is for 0, 1 and 2 negative votes."""
    market = [name for name in ("fear", "panic") if name in active]
    negative = sum((factors[name].vote.iloc[:, 0] < 0).astype(int) for name in market)
    return negative.map(dict(enumerate(sizes))) if market else None


def build_signals(data, config):
    factors = compute_factors(data, config)
    active = config["factors"]["active"]
    own_names = [name for name in config["factors"]["stock_factors"] if name in active]
    risk, rules = config["risk"], config["decision"]
    nifty = data.nifty["close"].dropna()
    above = nifty > ind.ema(nifty, risk["resume_ema"])
    return Signals(
        factors=factors,
        score=sum(factors[name].vote for name in active) / len(active),
        own=sum(factors[name].vote for name in own_names),
        strength=factors["strength"].value,
        atr=ind.atr(data.high, data.low, data.close, risk["atr_days"]),
        nifty_streak=ind.sessions_in_a_row(above).reindex(data.days).ffill().fillna(0),
        decide=week_end_days(data.days) if rules.get("weekly") else None,
        size=size_from_market(factors, active, rules["sizes"]) if rules.get("separate_jobs") else None,
    )


def wants_buy(score, own, settings):
    """The stock's own votes must agree too: a calm market alone can never cause a buy."""
    if settings.get("separate_jobs"):  # V2: only the stock's own three votes choose the stock
        return own >= settings["min_own_votes"]
    return score >= settings["buy_score"] - ROUNDING and own >= settings["min_own_votes"]


def wants_sell(score, settings, own=None):
    if settings.get("separate_jobs"):
        return own <= settings["sell_own_votes"]
    return score <= settings["sell_score"] + ROUNDING


def best_first(candidates):
    """Sorts (stock, score, strength): high score, then high strength, then the alphabet."""
    def key(item):
        stock, score, strength = item
        return -score, -strength if strength == strength else float("inf"), stock
    return sorted(candidates, key=key)
