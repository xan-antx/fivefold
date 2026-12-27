"""V2: runs the four versions, applies the acceptance rule from V2_PLAN.md, and builds the comparisons."""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from . import proofs
from .config import FRESH, RAW, RESULTS, ROOT, changed, load_config
from .data import load_dataset
from .engine import equal_parts
from .interest import interest_pot
from .metrics import curve_metrics
from .pipeline import run_period, save_json, save_run

FOLDER = RESULTS / "v2"
FROZEN_V2 = ROOT / "config_v2_frozen.yaml"
FINAL_TASKS = [("A+B", "unseen", "fresh", "fresh_stocks"),       # the main V2 result
               ("A+B", "unseen", "original", "second_look"),    # V1's result here was already known
               ("V1", "unseen", "original", "V1")]              # V1 replayed, only to add the interest figures
WEEKLY = {"weekly": True}
SEPARATE_JOBS = {"separate_jobs": True, "sell_own_votes": -1, "sizes": [1.0, 0.5, 0.0]}
CHANGES = {"V1": {}, "A": WEEKLY, "B": SEPARATE_JOBS, "A+B": {**WEEKLY, **SEPARATE_JOBS}}


def version_config(name):
    """The frozen V1 config plus the changes of one version."""
    return changed(load_config(ROOT / "config_frozen.yaml"), "decision", **CHANGES[name])


def compare_run(run, config):
    """The strategy next to every comparison, each with and without interest on idle cash."""
    start, end = run.metrics["period"]
    capital = float(config["risk"]["start_capital"])
    exposure = run.metrics["strategy"]["average_invested"]
    held_cash, held_value = equal_parts(run.data, config, start, end)
    held = held_value + held_cash
    days = held.index
    cash = {
        "strategy": run.result.equity["cash"],
        "buy_and_hold": pd.Series(held_cash, index=days),
        # The same stocks, but only with the share of money the strategy had invested on average.
        "same_exposure": pd.Series((1 - exposure) * capital + exposure * held_cash, index=days),
        "nifty": pd.Series(0.0, index=days),  # fully invested, so there is no idle cash
    }
    curves = {"strategy": run.result.equity["equity"], "buy_and_hold": held,
              "same_exposure": (1 - exposure) * capital + exposure * held, "nifty": run.curves["nifty"]}
    table, columns = {}, {}
    for name, curve in curves.items():
        pot = interest_pot(cash[name])
        table[name] = {"without_interest": curve_metrics(curve, capital),
                       "with_interest": curve_metrics(curve + pot, capital), "interest_earned": float(pot.iloc[-1])}
        columns[name], columns[f"{name}_with_interest"] = curve, curve + pot
    return table, pd.DataFrame(columns)


def run_version(task):
    """Runs one version on one period and saves everything in results/v2/."""
    name, period, group, label = task
    config, folder = version_config(name), RAW
    if group == "fresh":
        config["universe"], folder = load_config(FROZEN_V2)["fresh_universe"], FRESH
    start, end = config["periods"][period]
    run = run_period(config, start, end, load_dataset(end, folder, config))
    table, curves = compare_run(run, config)
    run.metrics["comparisons"] = table
    where = FOLDER / label / period
    save_run(run, f"v2/{label}/{period}")
    curves.index.name = "date"
    curves.to_csv(where / "curves.csv", lineterminator="\n")
    return label, period, run.metrics


def label_of(name):
    return name.replace("+", "_and_")


def choose(results):
    """The rule from V2_PLAN.md: best Calmar on development, then it must beat V1 four times."""
    def numbers(name, period):
        return results[name][period]["strategy"]
    pick = max(["A", "B", "A+B"], key=lambda name: numbers(name, "development")["calmar"])
    checks = {f"{measure} in {period}": {"V1": numbers("V1", period)[measure], pick: numbers(pick, period)[measure],
                                         "better": numbers(pick, period)[measure] > numbers("V1", period)[measure]}
              for period in ("development", "validation") for measure in ("calmar", "total_return")}
    return {"pick": pick, "checks": checks, "accepted": all(check["better"] for check in checks.values())}


def compare_versions():
    """Four versions, two periods, nothing after 2023."""
    tasks = [(name, period, "original", label_of(name)) for name in CHANGES
             for period in ("development", "validation")]
    with ProcessPoolExecutor(8) as pool:
        done = list(pool.map(run_version, tasks))
    results = {name: {} for name in CHANGES}
    for (name, period, *_), (_, _, metrics) in zip(tasks, done):
        results[name][period] = metrics
    decision = choose(results)
    save_json({"results": results, "decision": decision}, FOLDER / "comparison.json")
    return results, decision


def prove():
    """All six proofs for V2 on 2016-2023, and the luck test for development and validation separately."""
    results = proofs.run_all_proofs("v2", "original", "proofs")
    save_json(results, FOLDER / "proofs.json")
    with ProcessPoolExecutor(8) as pool:
        luck = {period: proofs.luck_test(pool, 8, "v2", "original", period) for period in ("development", "validation")}
    save_json(luck, FOLDER / "luck.json")
    return results, luck


def final_runs(record):
    """The fresh stocks first, then the second look. Called once by run.py after all safety checks."""
    for task in FINAL_TASKS:
        label, period, metrics = run_version(task)
        metrics.update(record)
        save_json(metrics, FOLDER / label / period / "metrics.json")
    luck, checks = {}, {}
    with ProcessPoolExecutor(8) as pool:
        for label, group in (("fresh_stocks", "fresh"), ("second_look", "original")):
            luck[label] = proofs.luck_test(pool, 8, "v2", group, "unseen")
            checks[label] = proofs.data_and_log_checks("v2", group, "unseen")
    save_json(luck, FOLDER / "luck_final.json")
    save_json(checks, FOLDER / "checks_final.json")
