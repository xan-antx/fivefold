"""Collects real examples for the written guides into results/facts.json. It changes no rule and no result."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fivefold.config import RESULTS, ROOT, load_config  # noqa: E402
from fivefold.data import load_dataset  # noqa: E402
from fivefold.decision import build_signals  # noqa: E402
from fivefold.explain import factor_rows, what_went_wrong  # noqa: E402
from fivefold.metrics import curve_metrics  # noqa: E402
from fivefold.pipeline import load_json, save_json  # noqa: E402

CONFIG = load_config(ROOT / "config_frozen.yaml")
EXAMPLES = {"fear": "2020-03-13", "panic": "2020-03-16", "panic_us_news": "2022-08-01"}


def cash_mix(period):
    """Holding the 10 stocks with only as much money as Fivefold had invested on average, the rest in cash."""
    curves = pd.read_csv(RESULTS / period / "curves.csv", parse_dates=["date"]).set_index("date")
    capital = CONFIG["risk"]["start_capital"]
    share = load_json(RESULTS / period / "metrics.json")["strategy"]["average_invested"]
    mix = capital * (1 - share) + share * curves["buy_and_hold"]
    return {"share_in_stocks": share, **curve_metrics(mix, capital)}


def story(trade, data, signals):
    stock, day = trade["stock"], trade["signal_date"]
    held = data.close[stock].loc[trade["entry_date"]:trade["exit_date"]]
    return {**trade.to_dict(), "atr_at_signal": signals.atr.at[day, stock], "close_at_signal": data.close.at[day, stock],
            "score": signals.score.at[day, stock], "highest_close": held.iloc[:-1].max(),
            "open_on_exit_day": data.open.at[trade["exit_date"], stock],
            "votes": factor_rows(signals, CONFIG["factors"]["active"], day, stock)}


if __name__ == "__main__":
    data = load_dataset(CONFIG["periods"]["unseen"][1])
    signals = build_signals(data, CONFIG)
    trades = pd.read_csv(RESULTS / "unseen" / "trades.csv", parse_dates=["signal_date", "entry_date", "exit_date"])
    closed = trades[trades["exit_reason"] != "open at end"]
    best, worst = closed.loc[closed["profit"].idxmax()], closed.loc[closed["profit"].idxmin()]
    crash = pd.read_csv(RESULTS / "development" / "curves.csv").set_index("date").loc["2020-01-01":"2020-04-30"]
    delivery_votes = signals.factors["delivery"].vote
    kept = next(t for _, t in trades.iterrows() if delivery_votes.at[t["signal_date"], t["stock"]] == 1)
    facts = {
        "delivery_example": {"stock": kept["stock"], "day": kept["signal_date"], "profit": kept["profit"],
                             "votes": factor_rows(signals, CONFIG["factors"]["active"], kept["signal_date"], kept["stock"])},
        "same_cash_share": {name: cash_mix(name) for name in ("development", "validation", "unseen")},
        "best_unseen_trade": story(best, data, signals),
        "worst_unseen_trade": {**story(worst, data, signals), "explained": what_went_wrong(worst, signals, data, CONFIG)},
        "crash_2020_drawdown": {name: float((curve / curve.cummax() - 1).min()) for name, curve in crash.items()},
        "factor_examples": {name: factor_rows(signals, CONFIG["factors"]["active"], pd.Timestamp(day), "RELIANCE")
                            for name, day in EXAMPLES.items()},
        "example_days": EXAMPLES,
        "profit_by_stock_unseen": trades.groupby("stock")["profit"].sum().round(0).to_dict(),
    }
    save_json(facts, RESULTS / "facts.json")
