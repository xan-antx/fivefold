"""Where does each version lose? All years, 2010-2026. A diagnosis only: it looks ahead on purpose and changes no rule."""
import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fivefold.config import OLD, RAW, RESULTS, load_config  # noqa: E402
from fivefold.data import load_dataset  # noqa: E402
from fivefold.decision import build_signals  # noqa: E402
from fivefold.engine import buy_and_hold, nifty_growth, run_backtest  # noqa: E402
from fivefold.metrics import period_returns, summarise  # noqa: E402
from fivefold.pipeline import save_json  # noqa: E402

PERIODS = {"2010-2015": ("2010-01-01", "2015-12-31", OLD), "2016-2023": ("2016-01-01", "2023-12-31", RAW),
           "2024-2026": ("2024-01-01", "2026-12-24", RAW)}
CONFIGS = {"V1": "config_frozen.yaml", "V2": "config_v2_frozen.yaml", "V3": "config_v3_frozen.yaml"}
KEEP = ["total_return", "yearly_return", "max_drawdown", "calmar", "trades", "win_rate", "average_invested", "fees", "slippage", "pauses"]
NO_COSTS = dict(stt=0, stamp_duty=0, exchange_fee=0, brokerage=0, gst=0, slippage=0)


def layers(v3):
    """V3 taken apart: start with its buy and sell votes alone, then add one rule at a time."""
    c = copy.deepcopy(v3)
    c["costs"].update(NO_COSTS)
    c["decision"]["sizes"] = [1.0, 1.0, 1.0]
    c["risk"].update(stop_atr=1000.0, tight_stop_atr=1000.0, risk_per_trade=1000.0, month_loss_limit=-9.0, drawdown_limit=9.0)
    steps = {"1. votes only": copy.deepcopy(c)}
    c["costs"] = copy.deepcopy(v3["costs"])
    steps["2. + costs"] = copy.deepcopy(c)
    c["risk"].update(stop_atr=4.0, tight_stop_atr=4.0, risk_per_trade=1000.0)
    steps["3. + stop at 4 x ATR and the 5-session wait"] = copy.deepcopy(c)
    c["risk"]["risk_per_trade"] = 0.01
    steps["4. + 1% risk size"] = copy.deepcopy(c)
    c["decision"]["sizes"] = v3["decision"]["sizes"]
    steps["5. + half size on fear or panic"] = copy.deepcopy(c)
    c["risk"]["month_loss_limit"] = v3["risk"]["month_loss_limit"]
    steps["6. + no buys after a -4% month"] = copy.deepcopy(c)
    c["risk"]["drawdown_limit"] = v3["risk"]["drawdown_limit"]
    steps["7. + pause at -12% = V3"] = copy.deepcopy(c)
    return steps


def run_one(task):
    kind, name, config, period = task
    start, end, folder = PERIODS[period]
    data = load_dataset(end, folder, config)
    result = run_backtest(data, build_signals(data, config), config, start, end)
    metrics = summarise(result, config)
    capital = config["risk"]["start_capital"]
    years = period_returns(result.equity["equity"], capital, "YE")
    return {"kind": kind, "name": name, "period": period, **{key: metrics[key] for key in KEEP},
            "years": {str(day.year): float(value) for day, value in years.items()}}


def benchmarks(period):
    config = load_config(ROOT / CONFIGS["V1"])
    start, end, folder = PERIODS[period]
    data = load_dataset(end, folder, config)
    curves = {"Same ten stocks, held": buy_and_hold(data, config, start, end), "Nifty 50": nifty_growth(data, config, start, end)}
    return {name: {str(day.year): float(v) for day, v in period_returns(curve, 1_000_000, "YE").items()} for name, curve in curves.items()}


def all_votes(period):
    """Every signal of V1, V2 and V3 as a table of +1, 0 and -1. Missing data stays empty."""
    start, end, folder = PERIODS[period]
    config = load_config(ROOT / CONFIGS["V1"])
    data = load_dataset(end, folder, config)
    first, third = build_signals(data, config), build_signals(data, load_config(ROOT / CONFIGS["V3"]))
    tables = {name: factor.vote.where(factor.value.notna()) for name, factor in first.factors.items()}
    tables["trend, V3 form"] = third.factors["trend"].vote.where(third.factors["trend"].value.notna())
    tables["V1 buy or sell level"] = (first.score >= 0.4 - 1e-9).astype(int) - (first.score <= -0.2 + 1e-9).astype(int)
    tables["V2 total, factors 1-3"] = first.own.clip(-1, 1)
    tables["V3 total, trend + delivery"] = third.own.clip(-1, 1)
    return data, {name: table.loc[start:end] for name, table in tables.items()}


def vote_edges(period):
    """Average return over the next 20 and 60 sessions after each vote, measured in two ways.

    against_the_ten: minus the average of the ten stocks over the same days. Fair for choosing between stocks.
    plain: the simple return, next to the simple return of an ordinary day.
    """
    data, tables = all_votes(period)
    rows = []
    for ahead in (20, 60):
        future = (data.open.shift(-ahead - 1) / data.open.shift(-1) - 1).reindex(next(iter(tables.values())).index)
        against = future.sub(future.mean(axis=1), axis=0)
        for name, votes in tables.items():
            for vote in (1, 0, -1):
                here = votes == vote
                if here.any().any():
                    rows.append({"signal": name, "vote": vote, "sessions_ahead": ahead, "period": period,
                                 "share_of_votes": float(here.sum().sum() / votes.notna().sum().sum()),
                                 "against_the_ten": float(against.where(here).stack().mean()),
                                 "plain": float(future.where(here).stack().mean()), "plain_all_days": float(future.stack().mean())})
    return rows


def yearly_gap(period):
    """For every year: return after a +1 vote minus return after a -1 vote, 60 sessions ahead, against the ten."""
    data, tables = all_votes(period)
    future = (data.open.shift(-61) / data.open.shift(-1) - 1).reindex(next(iter(tables.values())).index)
    against = future.sub(future.mean(axis=1), axis=0)
    rows = []
    for name, votes in tables.items():
        if name in ("fear", "panic"):  # the same for all ten stocks on a day, so use the plain return
            table = future
        else:
            table = against
        for year in sorted(set(votes.index.year)):
            up, down = (table.where(votes == v).loc[str(year)].stack().mean() for v in (1, -1))
            if up == up and down == down:
                rows.append({"signal": name, "year": year, "gap": float(up - down)})
    return rows


def after_stops(period):
    """What the stock did after V3 was stopped out, against what the ten stocks did."""
    config = load_config(ROOT / CONFIGS["V3"])
    start, end, folder = PERIODS[period]
    data = load_dataset(end, folder, config)
    trades = run_backtest(data, build_signals(data, config), config, start, end).trades
    stops = trades[trades["exit_reason"] == "stop"]
    days = data.days.get_indexer(stops["exit_date"])
    row = {"period": period, "stops": len(stops)}
    for ahead in (20, 60):
        moves = [(data.close[t.stock].iloc[i + ahead] / t.exit_price - 1, (data.close.iloc[i + ahead] / data.close.iloc[i] - 1).mean())
                 for t, i in zip(stops.itertuples(), days) if i + ahead < len(data.days)]
        table = pd.DataFrame(moves)
        row.update({f"after_{ahead}": float(table[0].mean()), f"ten_after_{ahead}": float(table[1].mean()), f"rose_{ahead}": float((table[0] > 0).mean())})
    return row


if __name__ == "__main__":
    configs = {name: load_config(ROOT / path) for name, path in CONFIGS.items()}
    tasks = [("version", name, config, period) for name, config in configs.items() for period in PERIODS]
    tasks += [("layer", name, config, period) for name, config in layers(configs["V3"]).items() for period in PERIODS]
    with ProcessPoolExecutor(8) as pool:
        runs, marks, edges = pool.map(run_one, tasks), pool.map(benchmarks, PERIODS), pool.map(vote_edges, PERIODS)
        gaps, stops = pool.map(yearly_gap, PERIODS), pool.map(after_stops, PERIODS)
        gaps, stops = pd.DataFrame([row for rows in gaps for row in rows]), list(stops)
        runs, marks, edges = list(runs), dict(zip(PERIODS, marks)), [row for rows in edges for row in rows]
    out = RESULTS / "all_years"
    save_json({"runs": runs, "benchmarks": marks}, out / "versions_and_layers.json")
    pd.DataFrame(edges).to_csv(out / "vote_edges.csv", index=False, lineterminator="\n")
    years = {}
    for row in runs:
        if row["kind"] == "version":
            for year, value in row["years"].items():
                years.setdefault(year, {})[row["name"]] = value
    for group in marks.values():
        for name, values in group.items():
            for year, value in values.items():
                years[year][name] = value
    table = pd.DataFrame(years).T.sort_index()
    table.rename_axis("year").to_csv(out / "every_year.csv", lineterminator="\n")
    # 10 lakh carried through all three periods. The periods are separate runs, joined end to end.
    joined = {name: float(1_000_000 * (1 + table[name]).prod()) for name in table.columns}
    beaten = {name: int((table[name] > table["Same ten stocks, held"]).sum()) for name in CONFIGS}
    save_json({"value_of_10_lakh_2010_to_2026": joined, "years_better_than_holding_of_17": beaten}, out / "summary.json")
    print(joined, beaten)
    pd.set_option("display.width", 200)
    print((table * 100).round(1).to_string())
    flat = pd.DataFrame([{k: v for k, v in row.items() if k != "years"} for row in runs])
    flat["costs"] = flat["fees"] + flat["slippage"]
    show = flat.assign(ret=(flat.total_return * 100).round(1), dd=(flat.max_drawdown * 100).round(1), cal=flat.calmar.round(2),
                       win=(flat.win_rate * 100).round(0), inv=(flat.average_invested * 100).round(0), costs=flat.costs.round(0))
    print(show[["kind", "name", "period", "ret", "dd", "cal", "trades", "win", "inv", "costs", "pauses"]].to_string(index=False))
    gaps.to_csv(out / "vote_gap_by_year.csv", index=False, lineterminator="\n")
    save_json(stops, out / "after_stops.json")
    e = pd.DataFrame(edges)
    for measure in ("against_the_ten", "plain"):
        print(measure)
        print((e.pivot_table(index=["signal", "vote"], columns=["sessions_ahead", "period"], values=measure) * 100).round(2).to_string())
    print((e[e.sessions_ahead == 20].pivot_table(index=["signal", "vote"], columns="period", values="share_of_votes") * 100).round(0).to_string())
    print((e.drop_duplicates(["sessions_ahead", "period"])[["sessions_ahead", "period", "plain_all_days"]]).round(4).to_string())
    g = gaps.groupby("signal")["gap"]
    print(pd.DataFrame({"years": g.count(), "years +1 did better": g.apply(lambda x: int((x > 0).sum())), "average gap %": (g.mean() * 100).round(2)}).to_string())
    print(stops)
