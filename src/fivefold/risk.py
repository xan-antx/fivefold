"""Position size, stops, and the limits that protect the whole account."""
import math
from dataclasses import dataclass

from .costs import buy_fee_rate, fixed_fee


def position_size(equity, price, atr, cash, config):
    """Whole shares: the smallest of the risk limit, the weight limit and the cash limit."""
    risk, costs = config["risk"], config["costs"]
    if not atr > 0:  # also true when atr is missing
        return 0
    by_risk = equity * risk["risk_per_trade"] / (risk["stop_atr"] * atr)
    by_weight = equity * risk["max_weight"] / price
    by_cash = (cash - fixed_fee(costs)) / (price * (1 + buy_fee_rate(costs)))
    return max(0, math.floor(min(by_risk, by_weight, by_cash)))


def raise_stop(old_stop, highest_close, atr, stop_atr):
    """The stop follows the highest close upwards. It never moves down."""
    return max(old_stop, highest_close - stop_atr * atr)


@dataclass
class AccountLimits:
    """Remembers the month's progress and whether trading is paused."""
    settings: dict
    month_start_equity: float
    peak: float
    month: object = None
    last_equity: float = 0.0
    target_hit: bool = False
    loss_hit: bool = False
    paused: bool = False
    pause_age: int = 0

    def start_day(self, day):
        """Call before each open. A new month starts with a clean slate."""
        if (day.year, day.month) != self.month:
            self.month_start_equity = self.last_equity or self.month_start_equity
            self.month, self.target_hit, self.loss_hit = (day.year, day.month), False, False

    def update(self, day, equity, nifty_streak):
        """Call once after each close. Returns the names of limits that changed today."""
        events = []
        self.last_equity = equity
        month_return = equity / self.month_start_equity - 1
        if not self.target_hit and month_return >= self.settings["month_target"]:
            self.target_hit = True
            events.append("month target hit")
        if not self.loss_hit and month_return <= self.settings["month_loss_limit"]:
            self.loss_hit = True
            events.append("month loss limit hit")

        if self.paused:
            self.pause_age += 1
            needed = self.settings["resume_sessions"]
            # The 20 good sessions must all come after the pause began.
            if self.pause_age >= needed and nifty_streak >= needed:
                self.paused = False
                self.peak = equity  # start again from here, or it would trigger at once
                events.append("resumed")
        else:
            self.peak = max(self.peak, equity)
            if equity <= self.peak * (1 - self.settings["drawdown_limit"]):
                self.paused, self.pause_age = True, 0
                events.append("paused")
        return events

    @property
    def stop_atr(self):
        return self.settings["tight_stop_atr"] if self.target_hit else self.settings["stop_atr"]

    def why_no_buying(self):
        if self.paused:
            return "account is paused after a large fall from its peak"
        if self.loss_hit:
            return "monthly loss limit was hit"
        return None
