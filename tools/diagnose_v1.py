"""Why is V1 weak? Uses 2016-2023 only. It explains V1 and changes nothing."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fivefold import proofs  # noqa: E402
from fivefold.config import RESULTS  # noqa: E402
from fivefold.engine import buy_and_hold  # noqa: E402
from fivefold.explain import broken_rules  # noqa: E402
from fivefold.pipeline import load_json, save_json  # noqa: E402


def tight_days(equity, risk):
    """Days whose close was in "tight stop" mode: the month had already reached +1.5%. Worked out afresh."""
    month = equity.index.to_period("M")
    month_start = equity.groupby(month).last().shift(1).fillna(risk["start_capital"])
    reached = pd.Series(equity.to_numpy() / month_start.loc[month].to_numpy() - 1 >= risk["month_target"], equity.index)
    return reached.groupby(month).cummax()


def rebuild_stop(trade, data, atr, tight, risk):
    """Follows one stop day by day without using the engine. Returns first stop, last stop, and if it ended tight."""
    def width(day):
        return risk["tight_stop_atr"] if tight.get(day, False) else risk["stop_atr"]
    days = data.days
    same_month = trade.signal_date.to_period("M") == trade.entry_date.to_period("M")
    ended_tight = same_month and bool(tight.get(trade.signal_date, False))
    first = stop = trade.entry_price - (risk["tight_stop_atr"] if ended_tight else risk["stop_atr"]) \
        * atr.at[trade.signal_date, trade.stock]
    highest = 0.0
    for day in days[(days >= trade.entry_date) & (days < trade.exit_date)]:
        highest = max(highest, data.close.at[day, trade.stock])
        candidate = highest - width(day) * atr.at[day, trade.stock]
        if candidate > stop:
            stop, ended_tight = candidate, bool(tight.get(day, False))
    return first, stop, ended_tight


def exit_label(trade, ended_tight):
    if trade.exit_reason != "stop":
        return trade.exit_reason
    return "stop at 1 x ATR, after a +1.5% month" if ended_tight else "stop at 4 x ATR"


def summary(group):
    return {"trades": len(group), "profit_after_costs": float(group["profit"].sum()),
            "costs": float(group["costs"].sum()), "average_return": float(group["return"].mean()),
            "win_rate": float((group["profit"] > 0).mean()), "median_sessions": float(group["sessions_held"].median())}


if __name__ == "__main__":
    config, data, signals, result = proofs.baseline()
    start, end = config["periods"]["proofs"]
    trades, equity = result.trades.copy(), result.equity
    trades["costs"] = trades["entry_fees"] + trades["exit_fees"] + trades["slippage"]
    tight = tight_days(equity["equity"], config["risk"])
    rebuilt = [rebuild_stop(t, data, signals.atr, tight, config["risk"]) for t in trades.itertuples()]
    trades["exit"] = [exit_label(t, stop[2]) for t, stop in zip(trades.itertuples(), rebuilt)]
    wrong_stops = sum(abs(stop[0] - t.first_stop) > 1e-6 or abs(stop[1] - t.last_stop) > 1e-6
                      for t, stop in zip(trades.itertuples(), rebuilt) if t.exit_reason == "stop")
    bought_tight = trades["first_stop"] > trades["entry_price"] - 2 * pd.Series(
        [signals.atr.at[t.signal_date, t.stock] for t in trades.itertuples()])
    traded = (trades["shares"] * trades["entry_price"]).sum() \
        + (trades["shares"] * trades["exit_price"])[trades["exit_reason"] != "open at end"].sum()
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    average = equity["equity"].mean()
    factors = {}
    for name, factor in signals.factors.items():
        votes = pd.Series([factor.vote.at[t.signal_date, t.stock] for t in trades.itertuples()], index=trades.index)
        factors[name] = {f"voted {v:+d}": summary(trades[votes == v]) for v in (1, 0, -1) if (votes == v).any()}
    cash = (equity["cash"] / equity["equity"])
    held = buy_and_hold(data, config, start, end)
    after = [(data.close[t.stock].shift(-20).at[t.exit_date] / t.exit_price - 1)
             for t in trades.itertuples() if t.exit_reason == "stop"]  # looks ahead on purpose: a diagnosis, not a signal
    facts = {
        "period": [start, end],
        "traded_rupees": float(traded), "turnover_per_year": float(traded / average / years),
        "trades_per_year": float(len(trades) / years),
        "costs": {"fees": float((trades["entry_fees"] + trades["exit_fees"]).sum()), "slippage": float(trades["slippage"].sum()),
                  "total": float(trades["costs"].sum()), "per_year_share_of_account": float(trades["costs"].sum() / average / years)},
        "profit_before_costs": float(trades["profit"].sum() + trades["costs"].sum()),
        "profit_after_costs": float(trades["profit"].sum()),
        "average_cash_share": float(cash.mean()), "days_fully_in_cash": float((equity["positions"] == 0).mean()),
        "average_positions": float(equity["positions"].mean()),
        "average_position_share": float((trades["shares"] * trades["entry_price"] / trades["equity_at_entry"]).mean()),
        "share_of_days_in_tight_mode": float(tight.mean()),
        "bought_with_a_tight_stop": summary(trades[bought_tight]),
        "bought_with_a_normal_stop": summary(trades[~bought_tight]),
        "exits": {name: summary(group) for name, group in trades.groupby("exit")},
        "profit_by_factor_vote_at_entry": factors,
        "average_move_20_sessions_after_a_stop": float(pd.Series(after).mean()),
        "share_of_stops_followed_by_a_rise": float((pd.Series(after).dropna() > 0).mean()),
        "held_total_return": float(held.iloc[-1] / config["risk"]["start_capital"] - 1),
        "bug_checks": {
            "stops that differ from an independent rebuild": int(wrong_stops),
            "trade log": proofs.check_trade_log(data, result, config)[0],
            "trades that broke a rule": sum(bool(broken_rules(t, signals, data, config))
                                            for _, t in trades.iterrows()),
            "leak test passed": load_json(RESULTS / "proofs.json")["leak_test"]["passed"]},
        "how_the_stop_was_chosen": load_json(RESULTS / "experiments.json"),
    }
    save_json(facts, RESULTS / "v2" / "diagnosis_v1.json")
