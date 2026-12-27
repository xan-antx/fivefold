"""Writes BACKTEST_REPORT.md. Every number comes from a file in results/."""
import pandas as pd

from .config import RESULTS, ROOT, load_config
from .metrics import period_returns
from .pipeline import load_json

TITLES = {"development": "Development 2016-2021", "validation": "Validation 2022-2023", "unseen": "Unseen 2024-2026"}
WHO = {"strategy": "Fivefold", "buy_and_hold": "Same 10 stocks, held", "nifty": "Nifty 50"}


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    return "\n".join(lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows])


def pct(value, digits=1):
    return "n/a" if value is None else f"{value:+.{digits}%}"


def rupees(value):
    return f"{'-' if value < 0 else ''}₹{abs(value):,.0f}"


def comparison(periods):
    rows = []
    for name, metrics in periods.items():
        for who, label in WHO.items():
            m = metrics[who]
            rows.append([TITLES[name], label, pct(m["total_return"]), pct(m["yearly_return"]),
                         f"-{m['max_drawdown']:.1%}", f"{m['calmar']:.2f}"])
    return table(["Period", "What", "Total return", "Yearly return", "Maximum drawdown", "Calmar"], rows)


def cash_mix_text(periods):
    """Is our smaller drawdown just the result of holding cash? The numbers come from tools/facts.py."""
    facts = load_json(RESULTS / "facts.json")
    if not facts:
        return ""
    rows = [[TITLES[name], f"{mix['share_in_stocks']:.0%}", pct(mix["total_return"]), f"-{mix['max_drawdown']:.1%}",
             f"{mix['calmar']:.2f}", pct(periods[name]["strategy"]["total_return"]),
             f"-{periods[name]['strategy']['max_drawdown']:.1%}"]
            for name, mix in facts["same_cash_share"].items() if name in periods]
    return ("A fair question is whether the smaller drawdown comes only from holding cash. This table buys the same "
            "10 stocks with only the share of money that Fivefold had invested on average, and leaves the rest in cash. "
            "It was added after the unseen test and changed no rule.\n\n"
            + table(["Period", "In stocks", "Mix return", "Mix drawdown", "Mix Calmar", "Fivefold return", "Fivefold drawdown"], rows))


def targets(periods, risk):
    def row(label, function):
        return [label] + [function(metrics["strategy"]) for metrics in periods.values()]
    return table(["Target or limit"] + [TITLES[name] for name in periods], [
        row(f"Month at {risk['month_target']:+.1%} or more", lambda m: f"{m['months_target_hit']} of {m['months']} months"),
        row(f"Year at {risk['year_target']:+.0%} or more", lambda m: f"{m['years_target_hit']} of {m['years']} years"),
        row("Month never below -4%", lambda m: f"{'met' if not m['months_below_loss_limit'] else 'missed'}, "
            f"worst {m['worst_month']:+.1%}"),
        row("Account never 12% below its peak", lambda m: f"{'met' if m['max_drawdown'] < risk['drawdown_limit'] else 'missed'}, "
            f"worst -{m['max_drawdown']:.1%}, {m['pauses']} pauses"),
        row("No trade loses more than 1% of the account", lambda m: f"{m['trades_losing_over_1pct']} trades did, "
            f"worst {m['worst_loss_share']:.2%}"),
    ])


def trading(periods):
    def row(label, function):
        return [label] + [function(metrics["strategy"]) for metrics in periods.values()]
    return table(["Trading"] + [TITLES[name] for name in periods], [
        row("Trades", lambda m: m["trades"]),
        row("Win rate, closed trades", lambda m: f"{m['win_rate']:.0%}"),
        row("Average win", lambda m: rupees(m["average_win"])),
        row("Average loss", lambda m: rupees(m["average_loss"])),
        row("Sessions held, median", lambda m: f"{m['median_sessions_held']:.0f}"),
        row("Money invested, average", lambda m: f"{m['average_invested']:.0%}"),
        row("Fees and taxes", lambda m: rupees(m["fees"])),
        row("Slippage", lambda m: rupees(m["slippage"])),
        row("Profit before costs", lambda m: rupees(m["final_equity"] - m["final_equity"] / (1 + m["total_return"]) + m["fees"] + m["slippage"])),
        row("Profit after costs", lambda m: rupees(m["final_equity"] - m["final_equity"] / (1 + m["total_return"]))),
    ])


def by_month_and_year(name, capital):
    curves = pd.read_csv(RESULTS / name / "curves.csv", parse_dates=["date"]).set_index("date")
    months = period_returns(curves["strategy"], capital, "ME")
    years = period_returns(curves, capital, "YE")
    rows = []
    for end, year in years.iterrows():
        inside = months[months.index.year == end.year]
        cells = [pct(inside[inside.index.month == m].iloc[0]) if m in inside.index.month else "" for m in range(1, 13)]
        rows.append([end.year] + cells + [f"**{pct(year['strategy'])}**", pct(year["buy_and_hold"]), pct(year["nifty"])])
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return table(["Year"] + names + ["Fivefold", "Held", "Nifty"], rows)


def big_losses(periods):
    rows = []
    for name in periods:
        trades = pd.read_csv(RESULTS / name / "trades.csv")
        share = -trades["profit"] / trades["equity_at_entry"]
        for index, t in trades[share > 0.01].iterrows():
            rows.append([t["stock"], t["entry_date"], t["exit_date"], rupees(t["planned_loss"]), rupees(-t["profit"]),
                         f"{share[index]:.2%}", t["exit_reason"]])
    return table(["Stock", "Bought", "Left", "Planned loss", "Actual loss", "Share of account", "Exit"], rows)


def proofs_text(proofs):
    removal, luck, leak = proofs["factor_removal"], proofs["luck_test"], proofs["leak_test"]
    helped = [r["removed"] for r in removal[1:] if r["helped_calmar"]]
    parts = ["### 1. Factor removal",
             f"Each factor was switched off and the test rerun. A factor helped if Calmar is lower without it. "
             f"**{len(helped)} of 5 helped: {', '.join(helped) or 'none'}.**",
             table(["Removed", "Total return", "Maximum drawdown", "Calmar", "Trades", "Did the factor help?"],
                   [[r["removed"], pct(r["total_return"]), f"-{r['max_drawdown']:.1%}", f"{r['calmar']:.2f}", r["trades"],
                     "" if r["removed"] == "nothing" else "yes" if r["helped_calmar"] else "no"] for r in removal]),
             "### 2. Leak test",
             f"**{'Passed' if leak['passed'] else 'Failed'}.** For {len(leak['dates'])} random dates we cut off all later data, "
             "and separately scrambled it. Then we compared every earlier vote, score, decision and account value.",
             "### 3. Luck test",
             f"**{'Passed' if luck['percentile']['calmar'] >= 0.95 else 'Not passed'}.** {luck['strategies']:,} random strategies "
             f"made about as many trades ({luck['average_random_trades']:.0f} on average, ours {luck['our_trades']}) with the same "
             "holding times, sizes and costs. The table shows the share of random strategies that did worse than ours.",
             table(["Measure", "Fivefold", "Random, middle one", "Share we beat"],
                   [[label, f"{luck['ours'][key]:.2f}" if key == "calmar" else f"{luck['ours'][key]:.1%}",
                     f"{luck['random_median'][key]:.2f}" if key == "calmar" else f"{luck['random_median'][key]:.1%}",
                     f"{luck['percentile'][key]:.1%}"]
                    for key, label in (("total_return", "Total return"), ("max_drawdown", "Maximum drawdown (smaller is better)"),
                                       ("calmar", "Calmar"))]),
             "### 4. Cost stress",
             table(["Case", "Total return", "Maximum drawdown", "Calmar", "Trades"],
                   [[r["case"], pct(r["total_return"]), f"-{r['max_drawdown']:.1%}", f"{r['calmar']:.2f}", r["trades"]]
                    for r in proofs["cost_stress"]]),
             "### 5. Refused trades",
             "What blocked trades would have made with the same entry and exit rules. A stock blocked many days in a row counts once.",
             table(["Group", "Trades", "Average return", "Win rate"],
                   [[r["group"], r["trades"], pct(r.get("average_return"), 2), f"{r['win_rate']:.0%}"]
                    for r in proofs["refused_trades"]["rows"]]),
             "### 6. Data and trade-log checks",
             table(["Check", "Result"], [[r["check"], r["status"]] for r in proofs["checks"]["trade_log"]]),
             "Data checks that need a comment:",
             table(["Check", "Found"], [[r["check"], r["detail"]] for r in proofs["checks"]["data"] if r["status"] != "pass"])]
    return "\n\n".join(parts)


def write_report(path=ROOT / "BACKTEST_REPORT.md", first_part=""):
    """`first_part` is the V2 text. The V1 part below it is the same as before V2."""
    config, votes = load_config(ROOT / "config_frozen.yaml"), load_json(RESULTS / "factor_votes.json")
    periods = {name: load_json(RESULTS / name / "metrics.json") for name in TITLES}
    periods = {name: metrics for name, metrics in periods.items() if metrics}
    capital, unseen = config["risk"]["start_capital"], periods.get("unseen")
    tries = load_json(RESULTS / "experiments.json")
    parts = [
        "# Backtest report",
        "This file is written by `python run.py report` from the files in `results/`. Nothing is typed by hand. "
        "The same numbers are in `reports/` as CSV and JSON files.",
        "A **backtest** replays the rules on old prices. **Drawdown** is the fall from the highest point so far. "
        "**Calmar** is the yearly return divided by the maximum drawdown. Each period starts with ₹10,00,000.",
        first_part, "# Part 4: the first version, V1",
        "## Results against both comparisons", comparison(periods),
        "Our stock prices include dividends. The Nifty 50 here does not, and it has no costs.",
        cash_mix_text(periods),
        "## Targets and limits", targets(periods, config["risk"]),
        "## Trades and costs", trading(periods),
        "## Profit and loss by month and year"]
    for name in periods:
        parts += [f"### {TITLES[name]}", by_month_and_year(name, capital)]
    parts += [
        "## Trades that lost more than 1% of the account", big_losses(periods),
        "A planned loss does not include costs, and a stop cannot protect against a price that opens far lower.",
        "## How often each factor votes, 2016-2021",
        table(["Factor", "+1", "0", "-1", "of which missing data"],
              [[name] + [f"{row[key]:.0%}" for key in ("votes +1", "votes 0", "votes -1", "missing")]
               for name, row in votes["votes"].items()]),
        "Overlap between votes. 1 means two factors always agree. 0 means they are unrelated.",
        table([""] + list(votes["overlap"]), [[name] + [f"{row[other]:.2f}" for other in votes["overlap"]]
                                              for name, row in votes["overlap"].items()]),
        "## Settings we tried, development data only",
        "The three alternatives and the choice rule (highest Calmar) were written down before running them.",
        table(["Case", "Total return", "Maximum drawdown", "Calmar", "Trades"],
              [[r["case"], pct(r["total_return"]), f"-{r['max_drawdown']:.1%}", f"{r['calmar']:.2f}", r["trades"]] for r in tries]),
        "## The six proofs, 2016-2023", proofs_text(load_json(RESULTS / "proofs.json"))]
    if unseen:
        parts += ["## Record of the unseen test",
                  f"Run once at {unseen['run_at']} on commit `{unseen['commit'][:10]}`. "
                  f"SHA-256 of the frozen config: `{unseen['config_sha256']}`."]
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8", newline="\n")
