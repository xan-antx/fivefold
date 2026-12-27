"""Checks the fresh V2 result without the engine, and collects real examples for the guides. Changes no rule."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

from diagnose_v1 import exit_label, rebuild_stop, summary, tight_days  # noqa: E402
from facts import story  # noqa: E402
from fivefold import proofs  # noqa: E402
from fivefold.config import RESULTS  # noqa: E402
from fivefold.explain import broken_rules, make_card, what_went_wrong  # noqa: E402
from fivefold.pipeline import run_period, save_json  # noqa: E402
from fivefold.data import load_dataset  # noqa: E402


def rebuild_equity(trades, data, days, capital):
    """Daily account value from the trade log and prices alone."""
    total = pd.Series(float(capital), index=days)
    for t in trades.itertuples():
        close = data.close[t.stock].reindex(days)
        open_days, after = (days >= t.entry_date) & (days < t.exit_date), days >= t.exit_date
        total[open_days] += t.shares * (close[open_days] - t.entry_price) - t.entry_fees
        total[after] += t.profit
    return total


def study_facts(*study):
    config, data, signals, result = proofs.baseline(*study)
    trades, equity, risk = result.trades.copy(), result.equity["equity"], config["risk"]
    tight = tight_days(equity, risk)
    stops = [rebuild_stop(t, data, signals.atr, tight, risk) for t in trades.itertuples()]
    trades["exit"] = [exit_label(t, stop[2]) for t, stop in zip(trades.itertuples(), stops)]
    trades["costs"] = trades["entry_fees"] + trades["exit_fees"] + trades["slippage"]
    size = signals.size.loc[trades["signal_date"]].to_numpy()
    rebuilt = rebuild_equity(trades, data, equity.index, risk["start_capital"])
    return {
        "worst_daily_equity_gap_rupees": float((rebuilt - equity).abs().max()),
        "stops_that_differ_from_a_rebuild": int(sum(abs(s[1] - t.last_stop) > 1e-6 for t, s in zip(trades.itertuples(), stops)
                                                if t.exit_reason == "stop")),
        "trades_that_broke_a_rule": sum(bool(broken_rules(t, signals, data, config)) for _, t in result.trades.iterrows()),
        "profit_before_costs": float(trades["profit"].sum() + trades["costs"].sum()),
        "costs": float(trades["costs"].sum()), "profit_after_costs": float(trades["profit"].sum()),
        "share_of_days_in_tight_mode": float(tight.mean()),
        "exits": {name: summary(group) for name, group in trades.groupby("exit")},
        "full_and_half_size": {str(s): summary(trades[size == s]) for s in sorted(set(size))},
        "profit_by_stock": trades.groupby("stock")["profit"].sum().round(0).to_dict(),
        "refusals": result.refusals["reason"].value_counts().to_dict(),
    }


if __name__ == "__main__":
    fresh = ("v2", "fresh", "unseen")
    config, data, signals, result = proofs.baseline(*fresh)
    closed = result.trades[result.trades["exit_reason"] != "open at end"]
    best, worst = closed.loc[closed["profit"].idxmax()], closed.loc[closed["profit"].idxmin()]

    # A real card for the plan: RELIANCE's last buy in the second look, made with data up to that day only.
    config, _, _, second = proofs.baseline("v2", "original", "unseen")
    buys = second.decisions[(second.decisions["action"] == "BUY") & (second.decisions["stock"] == "RELIANCE")]
    day = buys["date"].iloc[-1]
    run = run_period(config, config["periods"]["unseen"][0], day, load_dataset(day))
    save_json({
        "fresh_stocks": study_facts(*fresh), "second_look": study_facts("v2", "original", "unseen"),
        "proof_period": study_facts("v2", "original", "proofs"),
        "best_fresh_trade": story(best, data, signals),
        "worst_fresh_trade": {**story(worst, data, signals), "explained": what_went_wrong(worst, signals, data, config)},
        "example_card": make_card(run.data, run.signals, run.result, config, day, "RELIANCE"),
        "example_card_account": float(run.result.equity["equity"].iloc[-1]),
    }, RESULTS / "v2" / "facts.json")
