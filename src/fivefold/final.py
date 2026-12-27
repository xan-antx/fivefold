"""The final rules: five factors with one equal vote each, and two safety limits. The rules are in FINAL_RULES.md."""
import copy
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache

import numpy as np
import pandas as pd

from . import factors
from . import indicators as ind
from .config import FRESH, OLD, RAW, RESULTS, ROOT, load_config
from .data import load_dataset
from .metrics import curve_metrics, period_returns, target_metrics
from .v4 import V4Signals, build_v4_signals, compare, equity_from_fills, run_v4

FROZEN = ROOT / "config_final.yaml"
FOLDER = RESULTS / "final"
STUDIES = {"2010-2015": ("2010-01-01", "2015-12-31", OLD), "2016-2023": ("2016-01-01", "2023-12-31", RAW),
           "2024-2026": ("2024-01-01", "2026-12-24", RAW), "unseen": ("2024-01-01", "2026-12-24", FRESH)}
OURS = ["2010-2015", "2016-2023", "2024-2026"]
VOTES = ["trend", "dip", "strength", "delivery", "volatility"]


def votes_of(signals, strength):
    """The five votes as tables of +1, 0 and -1, one row per day and one column per stock."""
    like = signals.delivery
    volatility = pd.DataFrame({stock: signals.fear_high for stock in like.columns}).astype(int)
    return {"trend": signals.factors["trend"].vote, "dip": signals.dip.astype(int), "strength": strength.vote,
            "delivery": signals.delivery, "volatility": volatility}


def build_signals(data, config):
    signals = build_v4_signals(data, config)
    strength = factors.strength(data, config["factors"]["strength"])
    signals.factors["strength"] = strength
    votes, rules = votes_of(signals, strength), config["places"]
    signals.share = rules["normal"] + rules["one_vote"] * sum(votes[name] for name in config["votes"])
    nifty = data.nifty["close"].dropna()
    above = nifty > ind.ema(nifty, config["safety"]["resume_ema"])
    signals.nifty_streak = ind.sessions_in_a_row(above).reindex(data.days).ffill().fillna(0)
    return signals


def study_config(study):
    config = load_config(FROZEN)
    if study == "unseen":
        config["universe"] = config["unseen_stocks"]
    return config


@lru_cache(maxsize=4)
def prepared(study):
    config, (start, end, folder) = study_config(study), STUDIES[study]
    data = load_dataset(end, folder, config)
    return config, data, build_signals(data, config), start, end


def checks_for(table, planned, limit):
    """The four checks of FINAL_RULES.md."""
    ours, held, mix = (table[name]["without_interest"] for name in ("strategy", "buy_and_hold", "same_exposure"))
    return {"largest fall smaller than holding": ours["max_drawdown"] < held["max_drawdown"],
            "at least 60% of the return of holding": ours["total_return"] >= 0.6 * held["total_return"],
            "better Calmar than the same share of cash": ours["calmar"] > mix["calmar"],
            "no planned loss above 1%": planned <= limit + 1e-9}


def run_study(study):
    """One full run: metrics, daily curves and the result itself."""
    config, data, signals, start, end = prepared(study)
    result, capital = run_v4(data, signals, config, start, end), config["places"]["start_capital"]
    table, curves, invested = compare(data, result, config, start, end)
    fills, equity = result.fills, result.equity["equity"]
    years = period_returns(curves, capital, "YE")
    months = period_returns(equity, capital, "ME")
    sold = fills[fills["reason"] == "level broken, half sold"]
    targets = {"start_capital": capital, "month_target": config["safety"]["month_target"], "month_loss_limit": -0.04, "year_target": 0.18}
    metrics = {"period": [start, end], "comparisons": table, "average_invested": invested, "fills": len(fills), "fees": float(fills["fees"].sum()),
               "slippage": float(fills["slippage"].sum()), "stops_hit": len(sold), "win_rate": win_rate(fills),
               "checks": checks_for(table, result.worst_planned_loss, config["safety"]["loss_per_trade"]),
               "worst_planned_loss": result.worst_planned_loss, "safety_events": [(str(day.date()), name) for day, name in result.events],
               "targets": target_metrics(equity, targets), "months": {f"{day:%Y-%m}": round(float(value), 5) for day, value in months.items()},
               "years": {str(day.year): row[["strategy", "buy_and_hold", "nifty"]].to_dict() for day, row in years.iterrows()},
               "worst_gap_to_rebuilt_equity_rupees": float((equity_from_fills(result, data, capital) - equity).abs().max()),
               "lowest_cash": float(result.equity["cash"].min())}
    return metrics, curves, result


def win_rate(fills):
    """The share of sales made above the average price paid for those shares."""
    wins = sales = 0
    for _, own in fills.groupby("stock"):
        shares = paid = 0.0
        for fill in own.itertuples():
            if fill.side == "buy":
                shares, paid = shares + fill.shares, paid + fill.shares * fill.price + fill.fees
            else:
                average = paid / shares
                wins, sales = wins + (fill.price - fill.fees / fill.shares > average), sales + 1
                shares, paid = shares - fill.shares, paid - average * fill.shares
    return wins / sales if sales else None


def factor_case(task):
    """The same run with one vote, or one safety rule, switched off."""
    study, name, votes, changes = task
    config, data, signals, start, end = prepared(study)
    config = copy.deepcopy(config)
    for section, values in changes.items():
        config[section].update(values)
    config["votes"] = votes
    result = run_v4(data, build_signals(data, config), config, start, end)
    m = curve_metrics(result.equity["equity"], config["places"]["start_capital"])
    return {"case": name, "period": study, **{key: m[key] for key in ("total_return", "max_drawdown", "calmar")}}


def leak_check(task):
    """Cuts, and separately scrambles, everything after one day. Earlier decisions and values must not change."""
    from .proofs import scramble_after
    study, day, seed = task
    config, data, signals, start, end = prepared(study)
    full, found = run_v4(data, signals, config, start, end), {}
    noisy = scramble_after(data, day, np.random.default_rng(seed))
    for name, other, last in (("cut", load_dataset(day, STUDIES[study][2], config), day), ("scrambled", noisy, end)):
        result = run_v4(other, build_signals(other, config), config, start, last)
        before = lambda table: table[table["date"] <= day].reset_index(drop=True)
        found[name] = not (before(full.decisions).equals(before(result.decisions)) and full.equity.loc[:day].equals(result.equity.loc[:day]))
    return {"period": study, "date": str(day.date()), **found}


def random_copies(task):
    """The same rules with all votes moved to random dates. Do the real dates matter?"""
    study, numbers = task
    config, data, signals, start, end = prepared(study)
    first, rows = data.days.searchsorted(pd.Timestamp(start)), []
    for number in numbers:
        shift = int(np.random.default_rng([config["proofs"]["seed"], number]).integers(60, len(data.days) - first - 60))
        values = signals.share.to_numpy().copy()
        values[first - 1:] = np.roll(values[first - 1:], shift, axis=0)
        moved = replace(signals, share=pd.DataFrame(values, signals.share.index, signals.share.columns))
        m = curve_metrics(run_v4(data, moved, config, start, end).equity["equity"], config["places"]["start_capital"])
        rows.append((m["total_return"], m["max_drawdown"], m["calmar"]))
    return rows


def luck(pool, studies, ours):
    answer = {}
    for study in studies:
        rows = np.array([row for part in pool.map(random_copies, [(study, range(n, 1000, 16)) for n in range(16)]) for row in part])
        m = ours[study]["comparisons"]["strategy"]["without_interest"]
        answer[study] = {"copies": len(rows), "return": float((rows[:, 0] < m["total_return"]).mean()),
                         "fall": float((rows[:, 1] > m["max_drawdown"]).mean()), "calmar": float((rows[:, 2] < m["calmar"]).mean())}
    return answer


def test_our_ten():
    """The ten stocks of the app: every period, the factor test, higher costs, the leak test and the luck test."""
    leaks = []
    for study, count in zip(OURS, (10, 14, 6)):
        _, data, _, start, end = prepared(study)
        days = data.days[(data.days >= start) & (data.days < end)]
        leaks += [(study, pd.Timestamp(day), n) for n, day in enumerate(sorted(np.random.default_rng(7).choice(days, count, replace=False)))]
    cases = [("all five factors", VOTES, {})] + [(f"without {name}", [v for v in VOTES if v != name], {}) for name in VOTES]
    cases += [("no overall safety limit", VOTES, {"safety": {"overall_fall": 9.0}}), ("no stop loss", VOTES, {"places": {"level_atr": 1000.0}, "safety": {"loss_per_trade": 9.0}}),
              ("costs x2", VOTES, {"costs": {"multiplier": 2}}), ("costs x3", VOTES, {"costs": {"multiplier": 3}})]
    with ProcessPoolExecutor(8) as pool:
        runs = pool.map(run_study, OURS)
        rows, found = pool.map(factor_case, [(study, *case) for study in OURS for case in cases]), pool.map(leak_check, leaks)
        runs, rows, found = dict(zip(OURS, runs)), list(rows), list(found)
        random = luck(pool, OURS, {study: run[0] for study, run in runs.items()})
    return runs, {"cases": rows, "leak_test": found, "leak_test_passed": not any(row["cut"] or row["scrambled"] for row in found), "random_dates": random}


def unseen_test():
    """The ten other stocks. run.py makes sure that this happens only once."""
    metrics, curves, result = run_study("unseen")
    with ProcessPoolExecutor(8) as pool:
        random = luck(pool, ["unseen"], {"unseen": metrics})
    return metrics, curves, result, random["unseen"]
