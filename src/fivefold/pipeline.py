"""Joins the steps: data, signals, backtest and comparisons for one period, and saves the results."""
import json
from dataclasses import dataclass

import pandas as pd

from .config import RESULTS
from .data import Dataset, load_dataset
from .decision import Signals, build_signals
from .engine import Result, buy_and_hold, nifty_growth, run_backtest
from .metrics import curve_metrics, summarise, target_metrics


@dataclass
class Run:
    data: Dataset
    signals: Signals
    result: Result
    curves: pd.DataFrame  # strategy, buy and hold, and Nifty side by side
    metrics: dict


def run_period(config, start, end, data=None):
    data = data if data is not None else load_dataset(end)
    signals = build_signals(data, config)
    result = run_backtest(data, signals, config, start, end)
    curves = pd.DataFrame({"strategy": result.equity["equity"],
                           "buy_and_hold": buy_and_hold(data, config, start, end),
                           "nifty": nifty_growth(data, config, start, end)})
    risk = config["risk"]
    metrics = {"period": [str(start), str(end)], "strategy": summarise(result, config)}
    for name in ("buy_and_hold", "nifty"):
        metrics[name] = {**curve_metrics(curves[name], risk["start_capital"]), **target_metrics(curves[name], risk)}
    return Run(data, signals, result, curves, metrics)


def save_json(value, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=str, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def save_run(run, name):
    folder = RESULTS / name
    folder.mkdir(parents=True, exist_ok=True)
    tables = {"curves": run.curves.reset_index(), "trades": run.result.trades, "refusals": run.result.refusals,
              "decisions": run.result.decisions, "events": run.result.events}
    for table_name, table in tables.items():
        table.to_csv(folder / f"{table_name}.csv", index=False, lineterminator="\n", float_format="%.6g"
                     if table_name == "decisions" else None)
    save_json(run.metrics, folder / "metrics.json")
