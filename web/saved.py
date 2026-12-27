"""Turns the files in results/ into the numbers for the Performance screen. Nothing is run again here."""
from functools import lru_cache

import pandas as pd

from fivefold.config import RESULTS, ROOT
from fivefold.metrics import drawdown, period_returns
from fivefold.pipeline import load_json

from .settings import SITE, config_for, kind_of, pick

DATES = ["signal_date", "entry_date", "exit_date"]
CURVES = {"strategy": "Fivefold", "buy_and_hold": "Same ten stocks, held", "nifty": "Nifty 50"}
HEAT_STEP, HEAT_STEPS = 0.015, 4  # one colour step per 1.5 points, four steps each way
YEAR_STEP = 0.06                  # whole years move more, so each step is wider
REPORTS = ROOT / "reports"
SPANS = {"2010-2015": (2010, 2015), "2016-2023": (2016, 2023), "2024-2026": (2024, 2026)}


@lru_cache(64)
def read_run(name):
    """The saved metrics, daily curves, trades and events of one run."""
    folder = RESULTS / pick("runs", name)["folder"]
    curves = pd.read_csv(folder / "curves.csv", parse_dates=["date"]).set_index("date")
    metrics = load_json(folder / "metrics.json")
    if kind_of(SITE["runs"][name]["version"]) == "places":  # V4 keeps a list of buys and sales, not whole trades
        plain = {who: part["without_interest"] for who, part in metrics["comparisons"].items()}
        return {**metrics, **plain}, curves, pd.read_csv(folder / "fills.csv", parse_dates=["date"]), None
    trades = pd.read_csv(folder / "trades.csv", parse_dates=DATES)
    events = pd.read_csv(folder / "events.csv", parse_dates=["date"])
    return metrics, curves, trades, events


def describe(name):
    run = pick("runs", name)
    return {"id": name, **{key: run[key] for key in ("version", "group", "period", "short", "tag", "note")},
            "version_name": SITE["versions"][run["version"]]["name"], "group_name": SITE["groups"][run["group"]]["name"],
            "file": f"results/{run['folder']}/metrics.json"}


def same_cash_share(name, metrics):
    """Holding the same stocks with only as much money as Fivefold had invested. V1 keeps it in facts.json."""
    if "comparisons" in metrics:
        return metrics["comparisons"]["same_exposure"]["without_interest"]
    return load_json(RESULTS / "facts.json")["same_cash_share"][SITE["runs"][name]["period"]]


def comparison_rows(name, metrics):
    keys = ("final_equity", "total_return", "yearly_return", "max_drawdown", "calmar")
    parts = {label: metrics[who] for who, label in CURVES.items()}
    parts["Same stocks, same cash share"] = same_cash_share(name, metrics)
    return [{"name": label, **{key: part[key] for key in keys}} for label, part in parts.items()]


def interest_rows(metrics):
    """Only V2 files hold the figures with interest on idle cash. They are shown apart, never as skill."""
    names = {**CURVES, "same_exposure": "Same stocks, same cash share"}
    return [{"name": names[who], **part["with_interest"]}
            for who, part in metrics.get("comparisons", {}).items()]


def heat_level(value, step=HEAT_STEP):
    """Colour step from -4 to +4. Zero means almost no change."""
    return max(-HEAT_STEPS, min(HEAT_STEPS, int(value / step)))


def month_table(curve, capital):
    """One row per year, with twelve months and the whole year."""
    months, years = period_returns(curve, capital, "ME"), period_returns(curve, capital, "YE")
    rows = []
    for end, total in years.items():
        cells = [None] * 12
        for day, value in months[months.index.year == end.year].items():
            cells[day.month - 1] = {"value": value, "level": heat_level(value)}
        rows.append({"year": end.year, "months": cells, "total": {"value": total, "level": heat_level(total)}})
    return rows


def year_table(curves, capital, target):
    years = period_returns(curves[list(CURVES)], capital, "YE")
    return [{"year": day.year, "target_hit": bool(row["strategy"] >= target),
             "profit": curves["strategy"][curves.index.year == day.year].iloc[-1]
             - (curves["strategy"][curves.index.year < day.year].iloc[-1] if day.year > years.index[0].year else capital),
             **row.to_dict()} for day, row in years.iterrows()]


def trade_rows(name):
    """The trade log. The row number is the trade's address: /api/trade/<run>/<number>."""
    trades = read_run(name)[2]
    names = SITE["stock_names"]
    keys = ["stock", *DATES, "entry_price", "exit_price", "shares", "profit", "return", "exit_reason", "sessions_held"]
    return [{"number": number, "company": names[row["stock"]], "costs": row["entry_fees"] + row["exit_fees"] + row["slippage"],
             **{key: row[key] for key in keys}} for number, row in trades.iterrows()]


def fill_rows(name):
    """Every buy and sale of V4. The row number is its address: /api/fill/<run>/<number>."""
    fills = read_run(name)[2]
    return [{"number": number, "company": SITE["stock_names"][row["stock"]], "value": row["shares"] * row["price"],
             "costs": row["fees"] + row["slippage"], **{key: row[key] for key in ("stock", "date", "side", "shares", "price", "reason")}}
            for number, row in fills.iterrows()]


def place_stats(metrics):
    costs = metrics["fees"] + metrics["slippage"]
    return {"fills": metrics["fills"], "costs": costs, "fees": metrics["fees"], "slippage": metrics["slippage"],
            "average_invested": metrics["average_invested"], "levels_broken": metrics["levels_broken"],
            "worst_month": metrics["targets"]["worst_month"], "best_month": metrics["targets"]["best_month"]}


def trade_stats(ours):
    keys = ("trades", "closed_trades", "win_rate", "average_win", "average_loss", "fees", "slippage", "median_sessions_held",
            "average_invested", "worst_loss_share", "trades_losing_over_1pct", "stops_hit", "pauses")
    return {**{key: ours[key] for key in keys}, "costs": ours["fees"] + ours["slippage"]}


def performance(name):
    metrics, curves, _, _ = read_run(name)
    kind = kind_of(pick("runs", name)["version"])
    risk = config_for(SITE["runs"][name]["version"])["risk"]
    capital, ours = risk["start_capital"], metrics["strategy"]
    counts = metrics["targets"] if kind == "places" else ours
    falls = curves[list(CURVES)].apply(lambda curve: drawdown(curve, capital))
    return {
        "run": describe(name), "kind": kind, "start": curves.index[0], "end": curves.index[-1], "capital": capital,
        "comparison": comparison_rows(name, metrics), "interest": interest_rows(metrics),
        "series": [{"id": who, "name": label, "growth": points(curves[who]), "fall": points(falls[who])}
                   for who, label in CURVES.items()],
        "months": month_table(curves["strategy"], capital), "years": year_table(curves, capital, risk["year_target"]),
        "stats": {**(place_stats(metrics) if kind == "places" else trade_stats(ours)), "profit": ours["final_equity"] - capital},
        "targets": [
            {"name": "Months at the target or better", "goal": risk["month_target"], "hit": counts["months_target_hit"], "of": counts["months"]},
            {"name": "Years at the target or better", "goal": risk["year_target"], "hit": counts["years_target_hit"], "of": counts["years"]},
            {"name": "Months at the loss limit or worse", "goal": risk["month_loss_limit"], "hit": counts["months_below_loss_limit"], "of": counts["months"]},
        ],
        "month_target": risk["month_target"], "year_target": risk["year_target"],
        "record": {key: metrics[key] for key in ("run_at", "commit", "config_sha256") if key in metrics},
        "trades": [] if kind == "places" else trade_rows(name), "fills": fill_rows(name) if kind == "places" else [],
    }


def points(series):
    return [[day, value] for day, value in series.dropna().items()]


def compare_versions():
    """All versions on the same ten stocks and years, from the files in reports/, and the main test of each."""
    table = pd.read_csv(REPORTS / "every_year_all_versions.csv", index_col="year")
    values = load_json(REPORTS / "v4_summary.json")["value_of_10_lakh_from_2010_to_2026"]
    names = {version["name"]: version["summary"] for version in SITE["versions"].values()}
    top = max(values.values())
    grown = {name: (1 + table.loc[first:last]).prod() - 1 for name, (first, last) in SPANS.items()}
    tests = []
    for row in SITE["main_tests"]:
        metrics, run = read_run(row["run"])[0], describe(row["run"])
        tests.append({**run, "note": row["note"], "ours": metrics["strategy"], "held": metrics["buy_and_hold"]})
    years = [{"year": year, "cells": [{"name": name, "value": value, "level": heat_level(value, YEAR_STEP)} for name, value in row.items()],
              "best": row.idxmax()} for year, row in table.iterrows()]
    return {"names": list(table.columns), "values": [{"name": name, "value": value, "bar": value / top, "note": names.get(name, "")}
                                                     for name, value in values.items()],
            "spans": [{"name": name, "returns": row.to_dict()} for name, row in grown.items()], "years": years, "tests": tests,
            "v4_ahead": int((table["V4"] > table["Same ten stocks, held"]).sum()), "of_years": len(table)}
