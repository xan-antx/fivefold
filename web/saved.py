"""Turns the files in results/ into the numbers for the Performance screen. Nothing is run again here."""
from functools import lru_cache

import pandas as pd

from fivefold.config import RESULTS
from fivefold.metrics import drawdown, period_returns
from fivefold.pipeline import load_json

from .settings import SITE, config_for, pick

DATES = ["signal_date", "entry_date", "exit_date"]
CURVES = {"strategy": "Fivefold", "buy_and_hold": "Same ten stocks, held", "nifty": "Nifty 50"}
HEAT_STEP, HEAT_STEPS = 0.015, 4  # one colour step per 1.5 points, four steps each way


@lru_cache(64)
def read_run(name):
    """The saved metrics, daily curves, trades and events of one run."""
    folder = RESULTS / pick("runs", name)["folder"]
    curves = pd.read_csv(folder / "curves.csv", parse_dates=["date"]).set_index("date")
    trades = pd.read_csv(folder / "trades.csv", parse_dates=DATES)
    events = pd.read_csv(folder / "events.csv", parse_dates=["date"])
    return load_json(folder / "metrics.json"), curves, trades, events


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
    return [{"name": names[who], "earned": part["interest_earned"], **part["with_interest"]}
            for who, part in metrics.get("comparisons", {}).items()]


def heat_level(value):
    """Colour step from -4 to +4. Zero means almost no change."""
    return max(-HEAT_STEPS, min(HEAT_STEPS, int(value / HEAT_STEP)))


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


def performance(name):
    metrics, curves, _, _ = read_run(name)
    risk = config_for(pick("runs", name)["version"])["risk"]
    capital, ours = risk["start_capital"], metrics["strategy"]
    falls = curves[list(CURVES)].apply(lambda curve: drawdown(curve, capital))
    return {
        "run": describe(name), "start": curves.index[0], "end": curves.index[-1], "capital": capital,
        "comparison": comparison_rows(name, metrics), "interest": interest_rows(metrics),
        "series": [{"id": who, "name": label, "growth": points(curves[who]), "fall": points(falls[who])}
                   for who, label in CURVES.items()],
        "months": month_table(curves["strategy"], capital), "years": year_table(curves, capital, risk["year_target"]),
        "stats": {**{key: ours[key] for key in ("trades", "closed_trades", "win_rate", "average_win", "average_loss", "fees", "slippage",
                                                "median_sessions_held", "average_invested", "worst_loss_share",
                                                "trades_losing_over_1pct", "stops_hit", "pauses")},
                  "costs": ours["fees"] + ours["slippage"], "profit": ours["final_equity"] - capital},
        "targets": [
            {"name": "Months at the target or better", "goal": risk["month_target"], "hit": ours["months_target_hit"], "of": ours["months"]},
            {"name": "Years at the target or better", "goal": risk["year_target"], "hit": ours["years_target_hit"], "of": ours["years"]},
            {"name": "Months at the loss limit or worse", "goal": risk["month_loss_limit"], "hit": ours["months_below_loss_limit"], "of": ours["months"]},
        ],
        "month_target": risk["month_target"], "year_target": risk["year_target"],
        "record": {key: metrics[key] for key in ("run_at", "commit", "config_sha256") if key in metrics},
        "trades": trade_rows(name),
    }


def points(series):
    return [[day, value] for day, value in series.dropna().items()]


def compare_versions():
    """V1 next to V2 on the same stocks and years, and the rule that accepted V2."""
    def numbers(name):
        if name is None:
            return None
        metrics = read_run(name)[0]
        ours, held = metrics["strategy"], metrics["buy_and_hold"]
        return {"run": name, "held_return": held["total_return"], "held_calmar": held["calmar"],
                **{key: ours[key] for key in ("total_return", "max_drawdown", "calmar", "trades", "win_rate", "average_invested")},
                "costs": ours["fees"] + ours["slippage"]}
    decision = load_json(RESULTS / "v2" / "comparison.json")
    if decision is None:
        return None
    decision = decision["decision"]
    checks = [{"name": name, "v1": row["V1"], "v2": row[decision["pick"]], "better": row["better"],
               "percent": name.startswith("total_return")} for name, row in decision["checks"].items()]
    return {"rows": [{**row, "v1": numbers(row["v1"]), "v2": numbers(row["v2"])} for row in SITE["compare"]],
            "checks": checks, "accepted": decision["accepted"]}
