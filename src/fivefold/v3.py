"""V3: four candidates for a steadier rule, judged by the rule in V3_PLAN.md."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import proofs
from .config import OLD, OLD_PERIOD, RESULTS, ROOT, changed, load_config
from .data import load_dataset
from .pipeline import run_period, save_json, save_run
from .robust import sweep
from .v2 import compare_run

FOLDER = RESULTS / "v3"
FROZEN_V3 = ROOT / "config_v3_frozen.yaml"
PERIODS = ("development", "validation")
MEASURES = {"middle return": ("total_return", "median"), "middle Calmar": ("calmar", "median"),
            "worst weekday's return": ("total_return", "min"), "worst weekday's Calmar": ("calmar", "min")}


def candidates():
    """V2 and the four candidates. Each candidate adds one change to the one before."""
    v2 = load_config(ROOT / "config_v2_frozen.yaml")
    s1 = changed(v2, "risk", tight_stop_atr=v2["risk"]["stop_atr"])
    s2 = changed(s1, "risk", max_positions=10, max_weight=0.10)
    s3 = changed(s2, "factors", trend={**v2["factors"]["trend"], "steady": True})
    s4 = changed(s3, "factors", active=[name for name in v2["factors"]["active"] if name != "strength"])
    return {"V2": v2, "S1": s1, "S2": s2, "S3": s3, "S4": s4}


def summary(table):
    """The middle, worst and best of the five weekdays, for every candidate and period."""
    rows = {}
    for (name, period), group in table[table["left_out"].isna()].groupby(["name", "period"]):
        row = {label: float(getattr(group[column], how)()) for label, (column, how) in MEASURES.items()}
        row.update({"best weekday's return": float(group["total_return"].max()),
                    "swing between weekdays": float(group["total_return"].max() - group["total_return"].min()),
                    "worst drawdown": float(group["max_drawdown"].max()), "middle trades": float(group["trades"].median()),
                    "middle invested": float(group["average_invested"].median()),
                    "middle costs": float((group["fees"] + group["slippage"]).median())})
        without = table[(table["name"] == name) & (table["period"] == period) & table["left_out"].notna()]
        if len(without):
            row["leave one stock out, return"] = [float(without["total_return"].min()), float(without["total_return"].max())]
        rows.setdefault(name, {})[period] = row
    return rows


def choose(rows):
    pick = max((name for name in rows if name != "V2"), key=lambda name: rows[name]["development"]["middle Calmar"])
    checks = [{"period": period, "measure": label, "V2": rows["V2"][period][label], "pick": rows[pick][period][label],
               "better": rows[pick][period][label] > rows["V2"][period][label]} for period in PERIODS for label in MEASURES]
    return {"pick": pick, "checks": checks, "accepted": all(check["better"] for check in checks)}


def compare():
    table = sweep(candidates(), PERIODS)
    rows = summary(table)
    decision = choose(rows)
    FOLDER.mkdir(parents=True, exist_ok=True)
    table.to_csv(FOLDER / "sweep.csv", index=False, lineterminator="\n")
    save_json({"summary": rows, "decision": decision}, FOLDER / "comparison.json")
    return rows, decision


def run_frozen(period):
    """The frozen V3 on one period, with every comparison, saved in results/v3/. "old" means 2010-2015."""
    config = load_config(FROZEN_V3)
    dates = OLD_PERIOD if period == "old" else config["periods"][period]
    run = run_period(config, *dates, load_dataset(dates[1], OLD, config) if period == "old" else None)
    table, curves = compare_run(run, config)
    run.metrics["comparisons"] = table
    save_run(run, f"v3/{period}")
    save_json(run.metrics, FOLDER / period / "metrics.json")
    curves.rename_axis("date").to_csv(FOLDER / period / "curves.csv", lineterminator="\n")
    return run.metrics


def prove():
    """All six proofs on 2016-2023, and the luck test for each period, 2024-2026 included."""
    results = proofs.run_all_proofs("v3", "original", "proofs")
    save_json(results, FOLDER / "proofs.json")
    with ProcessPoolExecutor(8) as pool:
        luck = {period: proofs.luck_test(pool, 8, "v3", "original", period) for period in (*PERIODS, "unseen")}
    save_json(luck, FOLDER / "luck.json")
    return results, luck


def old_years(record):
    """The single run on 2010-2015, with random strategies, data checks and trade-log checks."""
    metrics = run_frozen("old")
    metrics.update(record)
    save_json(metrics, FOLDER / "old" / "metrics.json")
    with ProcessPoolExecutor(8) as pool:
        luck = proofs.luck_test(pool, 8, "v3", "old", "old")
    save_json(luck, FOLDER / "old" / "luck.json")
    save_json(proofs.data_and_log_checks("v3", "old", "old"), FOLDER / "old" / "checks.json")
    return metrics, luck


def next_year_range(simulations=5000, block=20, sessions=250):
    """A rough range for the next 12 months: past days are redrawn in blocks of 20, many times over.

    It assumes the future behaves like 2016-2026. That is a guess, not a forecast.
    """
    curves = [pd.read_csv(FOLDER / period / "curves.csv")[["strategy", "buy_and_hold", "nifty"]].pct_change().dropna()
              for period in (*PERIODS, "unseen")]
    days = pd.concat(curves).to_numpy()
    rng = np.random.default_rng(2026)
    starts = rng.integers(0, len(days) - block, size=(simulations, sessions // block + 1))
    rows = (starts[:, :, None] + np.arange(block)).reshape(simulations, -1)[:, :sessions]
    growth = np.cumprod(1 + days[rows], axis=1)
    peak = np.maximum(np.maximum.accumulate(growth, axis=1), 1)
    fall = (1 - growth / peak).max(axis=1)
    answer = {}
    for n, name in enumerate(("strategy", "buy_and_hold", "nifty")):
        result = growth[:, -1, n] - 1
        answer[name] = {"bad year (1 in 10)": float(np.percentile(result, 10)), "middle year": float(np.median(result)),
                        "good year (1 in 10)": float(np.percentile(result, 90)), "chance of a loss": float((result < 0).mean()),
                        "middle largest fall": float(np.median(fall[:, n])), "bad largest fall (1 in 10)": float(np.percentile(fall[:, n], 90))}
    save_json(answer, FOLDER / "next_year_range.json")
    return answer
