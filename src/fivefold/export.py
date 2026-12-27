"""Copies all V1 and V2 results into reports/ as plain CSV and JSON files that are easy to read or plot."""
import pandas as pd

from .config import RESULTS, ROOT
from .metrics import period_returns
from .pipeline import load_json, save_json

OUT = ROOT / "reports"
V2, V3 = RESULTS / "v2", RESULTS / "v3"
# run name -> (version, stocks, period, status, folder). V1's folders in results/v2 are exact replays of V1.
RUNS = {
    "v3_2010_2015": ("V3", "original ten", "2010-2015", "years before the design, run once, Crowd Panic missing", "../v3/old"),
    "v3_2024_2026": ("V3", "original ten", "2024-2026", "already seen period, not a test", "../v3/unseen"),
    "v3_validation": ("V3", "original ten", "2022-2023", "used to accept or reject", "../v3/validation"),
    "v3_development": ("V3", "original ten", "2016-2021", "used to choose", "../v3/development"),
    "v2_fresh_test": ("V2", "ten new stocks", "2024-2026", "main V2 test, run once, same market period as V1's test", "fresh_stocks/unseen"),
    "v2_second_look": ("V2", "original ten", "2024-2026", "second look, not unseen", "second_look/unseen"),
    "v1_unseen": ("V1", "original ten", "2024-2026", "V1's unseen test, run once", "V1/unseen"),
    **{f"{name.lower()}_{period}": (version, "original ten", years, status, f"{name}/{period}")
       for period, years, status in (("development", "2016-2021", "used to choose"), ("validation", "2022-2023", "used to accept or reject"))
       for name, version in (("V1", "V1"), ("A", "A, weekly decisions"), ("B", "B, separate jobs"), ("A_and_B", "V2 (A+B)"))},
}
WHO = {"strategy": "Fivefold", "buy_and_hold": "same stocks, held", "same_exposure": "same stocks, same cash share", "nifty": "Nifty 50"}


def write_csv(rows, name):
    pd.DataFrame(rows).to_csv(OUT / name, index=False, lineterminator="\n")


def label(run):
    version, stocks, period, status, _ = RUNS[run]
    return {"run": run, "version": version, "stocks": stocks, "period": period, "status": status}


def result_rows():
    rows = []
    for run, (*_, folder) in RUNS.items():
        metrics = load_json(V2 / folder / "metrics.json")
        m = metrics["strategy"]
        for who, name in WHO.items():
            for interest in ("without_interest", "with_interest"):
                numbers = metrics["comparisons"][who][interest]
                row = {**label(run), "who": name, "interest_on_cash": interest == "with_interest", **numbers}
                if who == "strategy":
                    row.update(trades=m["trades"], win_rate=m["win_rate"], costs_rupees=m["fees"] + m["slippage"],
                               average_invested=m["average_invested"], months=m["months"],
                               months_at_target=m["months_target_hit"], years=m["years"], years_at_target=m["years_target_hit"],
                               worst_month=m["worst_month"], trades_losing_over_1pct=m["trades_losing_over_1pct"],
                               worst_trade_loss_share=m["worst_loss_share"], pauses=m["pauses"])
                rows.append(row)
    return rows


def time_tables():
    """Daily account values, and returns by month and year, for every run."""
    daily, monthly, yearly = [], [], []
    for run, (*_, folder) in RUNS.items():
        curves = pd.read_csv(V2 / folder / "curves.csv", parse_dates=["date"]).set_index("date")
        daily.append(curves.round(2).reset_index().assign(run=run))
        for frequency, rows, pattern in (("ME", monthly, "%Y-%m"), ("YE", yearly, "%Y")):
            table = period_returns(curves, 1_000_000, frequency)
            table.index = table.index.strftime(pattern)
            rows.append(table.round(6).rename_axis("when").reset_index().assign(run=run))
    for tables, name in ((daily, "daily_values.csv"), (monthly, "monthly_returns.csv"), (yearly, "yearly_returns.csv")):
        table = pd.concat(tables)
        write_csv(table[["run"] + [c for c in table.columns if c != "run"]], name)


def luck_rows():
    v1, v2 = load_json(RESULTS / "proofs.json")["luck_test"], load_json(V2 / "proofs.json")["luck_test"]
    split, final = load_json(V2 / "luck.json"), load_json(V2 / "luck_final.json")
    third = load_json(V3 / "luck.json")
    studies = {("V1", "original ten", "2016-2023"): v1, ("V2", "original ten", "2016-2023"): v2,
               ("V2", "original ten", "2016-2021"): split["development"], ("V2", "original ten", "2022-2023"): split["validation"],
               ("V2", "ten new stocks", "2024-2026"): final["fresh_stocks"], ("V2", "original ten", "2024-2026, second look"): final["second_look"],
               ("V3", "original ten", "2016-2023"): load_json(V3 / "proofs.json")["luck_test"],
               ("V3", "original ten", "2016-2021"): third["development"], ("V3", "original ten", "2022-2023"): third["validation"],
               ("V3", "original ten", "2024-2026, already seen"): third["unseen"],
               ("V3", "original ten", "2010-2015, before the design"): load_json(V3 / "old" / "luck.json")}
    rows = []
    for (version, stocks, period), luck in studies.items():
        for interest, part in ((False, luck), (True, luck.get("with_interest"))):
            if part:
                rows.append({"version": version, "stocks": stocks, "period": period, "interest_on_cash": interest,
                             "random_strategies": luck["strategies"], "our_trades": luck["our_trades"],
                             **{f"share_beaten_{key}": value for key, value in part["percentile"].items()},
                             **{f"random_median_{key}": value for key, value in part["random_median"].items()}})
    return rows


def v4_files():
    """V4 runs on its own three periods, so it gets its own files."""
    folder, rows, daily, fills = RESULTS / "v4", [], [], []
    names = {**WHO, "strategy": "Fivefold V4"}
    years = pd.read_csv(RESULTS / "all_years" / "every_year.csv").set_index("year")
    for period in ("2010-2015", "2016-2023", "2024-2026"):
        metrics = load_json(folder / period / "metrics.json")
        for who, name in names.items():
            for interest in ("without_interest", "with_interest"):
                rows.append({"version": "V4", "period": period, "who": name, "interest_on_cash": interest == "with_interest",
                             **metrics["comparisons"][who][interest]})
        for year, values in metrics["years"].items():
            years.loc[int(year), "V4"] = values["strategy"]
        daily.append(pd.read_csv(folder / period / "curves.csv").round(2).assign(period=period))
        fills.append(pd.read_csv(folder / period / "fills.csv").assign(period=period))
    write_csv(rows, "v4_results.csv")
    write_csv(pd.concat(daily), "v4_daily_values.csv")
    write_csv(pd.concat(fills), "v4_every_buy_and_sale.csv")
    years = years[["V1", "V2", "V3", "V4", "Same ten stocks, held", "Nifty 50"]]
    write_csv(years.reset_index(), "every_year_all_versions.csv")
    joined = {name: float(1_000_000 * (1 + years[name]).prod()) for name in years.columns}
    save_json({"value_of_10_lakh_from_2010_to_2026": joined, "checks": {p: load_json(folder / p / "metrics.json")["checks"] for p in ("2010-2015", "2016-2023", "2024-2026")},
               "proofs": load_json(folder / "proofs.json")}, OUT / "v4_summary.json")


def final_files():
    """The final rules: results, daily values, trades, factor test and the unseen test."""
    folder, rows, daily, fills, months = RESULTS / "final", [], [], [], []
    names = {**WHO, "strategy": "Fivefold"}
    for study in ("2010-2015", "2016-2023", "2024-2026", "unseen"):
        metrics, stocks = load_json(folder / study / "metrics.json"), "ten other stocks, unseen" if study == "unseen" else "ten stocks of the app"
        for who, name in names.items():
            for interest in ("without_interest", "with_interest"):
                rows.append({"stocks": stocks, "period": "2024-2026" if study == "unseen" else study, "who": name, "interest_on_cash": interest == "with_interest",
                             **metrics["comparisons"][who][interest]})
        months += [{"run": study, "month": month, "return": value} for month, value in metrics["months"].items()]
        daily.append(pd.read_csv(folder / study / "curves.csv").round(2).assign(run=study))
        fills.append(pd.read_csv(folder / study / "fills.csv").assign(run=study))
    write_csv(rows, "final_results.csv")
    write_csv(months, "final_monthly_returns.csv")
    write_csv(pd.concat(daily), "final_daily_values.csv")
    write_csv(pd.concat(fills), "final_trades.csv")
    write_csv(load_json(folder / "proofs.json")["cases"], "final_factor_test.csv")


def export_all():
    OUT.mkdir(exist_ok=True)
    final_files()
    v4_files()
    write_csv(result_rows(), "results.csv")
    time_tables()
    dates = [pd.read_csv(V2 / folder / "trades.csv").assign(run=run) for run, (*_, folder) in RUNS.items()]
    trades = pd.concat(dates)
    write_csv(trades[["run"] + [c for c in trades.columns if c != "run"]], "trades.csv")
    write_csv(luck_rows(), "luck_test.csv")
    both = {"V1": load_json(RESULTS / "proofs.json"), "V2": load_json(V2 / "proofs.json"), "V3": load_json(V3 / "proofs.json")}
    write_csv([{"version": v, **row} for v, p in both.items() for row in p["factor_removal"]], "factor_removal.csv")
    write_csv([{"version": v, **row} for v, p in both.items() for row in p["cost_stress"]], "cost_stress.csv")
    write_csv([{"version": v, **row} for v, p in both.items() for row in p["refused_trades"]["rows"]], "refused_trades.csv")
    write_csv([{"version": v, **row} for v, p in both.items() for row in p["checks"]["trade_log"]]
              + [{"version": "V2, new stocks", **row} for row in load_json(V2 / "checks_final.json")["fresh_stocks"]["trade_log"]],
              "trade_log_checks.csv")
    write_csv([{"stocks": "original ten", **row} for row in both["V1"]["checks"]["data"]]
              + [{"stocks": "ten new stocks", **row} for row in load_json(V2 / "checks_final.json")["fresh_stocks"]["data"]]
              + [{"stocks": "original ten, 2008-2015", **row} for row in load_json(V3 / "old" / "checks.json")["data"]], "data_checks.csv")
    save_json(load_json(V2 / "diagnosis_v1.json"), OUT / "diagnosis_v1.json")
    save_json(load_json(V2 / "facts.json"), OUT / "examples_and_exits_v2.json")
    weekdays = pd.concat([pd.read_csv(V3 / "sweep.csv"), pd.read_csv(V3 / "sweep_2024_2026.csv")])
    write_csv(weekdays.replace({"name": {"S4": "V3 (S4)"}}), "swing_by_weekday_and_stock.csv")
    save_json(load_json(V3 / "comparison.json"), OUT / "v3_choice.json")
    save_json(load_json(V3 / "old" / "why.json"), OUT / "why_v3_failed_2010_2015.json")
    save_json(load_json(V3 / "next_year_range.json"), OUT / "next_year_range.json")
    fresh = load_json(V2 / "fresh_stocks" / "unseen" / "metrics.json")
    save_json({
        "decision": load_json(V2 / "comparison.json")["decision"],
        "leak_test_passed": {v: p["leak_test"]["passed"] for v, p in both.items()},
        "fresh_test_record": {key: fresh[key] for key in ("run_at", "commit", "config_sha256")},
        "disclosure": "V1's 2024-2026 result was already known when V2 was designed. No 2024-2026 number was used to choose V2.",
        "runs": {run: label(run) for run in RUNS},
    }, OUT / "summary.json")
