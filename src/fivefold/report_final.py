"""The first part of BACKTEST_REPORT.md: the final rules. Every number comes from a file in results/final/."""
from .config import RESULTS, load_config
from .final import FROZEN, OURS, VOTES
from .pipeline import load_json
from .report import pct, rupees, table

FOLDER = RESULTS / "final"
WHO = {"strategy": "Fivefold", "buy_and_hold": "Same ten stocks, held", "same_exposure": "Same stocks, same share of cash", "nifty": "Nifty 50"}


def rows_of(metrics, title):
    rows = []
    for who, name in WHO.items():
        m = metrics["comparisons"][who]["without_interest"]
        rows.append([title, name, pct(m["total_return"]), pct(m["yearly_return"]), f"-{m['max_drawdown']:.1%}", f"{m['calmar']:.2f}"])
    return rows


def month_table(metrics):
    months, rows = metrics["months"], []
    for year, values in metrics["years"].items():
        cells = [pct(months[f"{year}-{m:02d}"]) if f"{year}-{m:02d}" in months else "" for m in range(1, 13)]
        rows.append([year] + cells + [f"**{pct(values['strategy'])}**", pct(values["buy_and_hold"]), pct(values["nifty"])])
    return table(["Year", *"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "Fivefold", "Held", "Nifty"], rows)


def final_sections():
    config, runs = load_config(FROZEN), {study: load_json(FOLDER / study / "metrics.json") for study in [*OURS, "unseen"]}
    proofs, unseen = load_json(FOLDER / "proofs.json"), runs["unseen"]
    titles = {study: f"App stocks, {study}" for study in OURS} | {"unseen": "**Unseen stocks, 2024-2026**"}
    cases = {}
    for row in proofs["cases"]:
        cases.setdefault(row["case"], {})[row["period"]] = row
    base = cases["all five factors"]

    def column(label, function):
        return [label] + [function(runs[study]) for study in runs]
    factor_rows = []
    for name in VOTES:
        change = [base[p]["total_return"] - cases[f"without {name}"][p]["total_return"] for p in OURS]
        calmar = [base[p]["calmar"] - cases[f"without {name}"][p]["calmar"] for p in OURS]
        helped = sum(value > 0 for value in change)
        factor_rows.append([name.title(), *(f"{value * 100:+.1f}" for value in change), *(f"{value:+.2f}" for value in calmar), f"in {helped} of 3 periods"])
    other = [[case, *(f"{pct(cases[case][p]['total_return'])}, fall {cases[case][p]['max_drawdown']:.1%}" for p in OURS)]
             for case in ("all five factors", "no overall safety limit", "no stop loss", "costs x2", "costs x3")]
    return "\n\n".join([
        "# Part 1: the final rules",
        "These are the rules of the app. They are written in `FINAL_RULES.md` and were frozen before their first run. Older versions follow in the next parts.",
        "## The unseen test: ten other stocks, run once",
        f"Stocks: {', '.join(config['unseen_stocks'])}. Run at {unseen['run_at']} on commit `{unseen['commit'][:7]}`. "
        f"SHA-256 of the settings: `{unseen['config_sha256']}`.",
        table(["Test", "What", "Total return", "Yearly return", "Largest fall", "Calmar"], rows_of(unseen, "Unseen")),
        table(["Check written down before the test", "Met?"], [[name[0].upper() + name[1:], "yes" if ok else "no"] for name, ok in unseen["checks"].items()]),
        "**What this proves, and what not.** These rules had never run on these stocks. But an older version had, and it was known that holding them made about 26%. "
        "The market period is the same as in the other tests.",
        "## The ten stocks of the app",
        "These years were studied before the rules were written, and the stocks were chosen today. So this part is not proof.",
        table(["Period", "What", "Total return", "Yearly return", "Largest fall", "Calmar"], [row for study in OURS for row in rows_of(runs[study], study)]),
        "## Targets and limits",
        table(["Target or limit", *titles.values()], [
            column("Months at +1.5% or more", lambda m: f"{m['targets']['months_target_hit']} of {m['targets']['months']}"),
            column("Largest planned loss of one trade (limit 1%)", lambda m: f"{m['worst_planned_loss']:.2%}"),
            column("Overall limit of -12% was hit", lambda m: ", ".join(day for day, name in m["safety_events"] if name == "safety limit hit") or "never"),
            column("Largest fall in the end", lambda m: f"-{m['comparisons']['strategy']['without_interest']['max_drawdown']:.1%}"),
            column("Worst month", lambda m: pct(m["targets"]["worst_month"]))]),
        "The largest fall can be more than 12%. After the limit is hit, half of the shares stay, and the limit starts again when normal trading starts again.",
        "## Trades and costs",
        table(["Trades", *titles.values()], [
            column("Buys and sales", lambda m: m["fills"]), column("Win rate of sales", lambda m: f"{m['win_rate']:.0%}"),
            column("Stop losses hit", lambda m: m["stops_hit"]), column("Money invested, average", lambda m: f"{m['average_invested']:.0%}"),
            column("Fees and taxes", lambda m: rupees(m["fees"])), column("Slippage", lambda m: rupees(m["slippage"]))]),
        "A sale counts as won if its price is above the average price paid, after fees.",
        "## Did each factor help?",
        "Each factor was switched off once. The numbers are points of return and points of Calmar that the factor added. Plus means it helped.",
        table(["Factor", *(f"Return {p}" for p in OURS), *(f"Calmar {p}" for p in OURS), "Return was better"], factor_rows),
        "No factor helped a lot. The larger effects come from the safety rules and from costs. The overall limit cost return, and it did not make the largest fall smaller. It stays, because the brief asks for one and the rules were frozen:",
        table(["Case", *OURS], other),
        "## Checks on the program",
        f"Leak test on {len(proofs['leak_test'])} random days, with later prices hidden and with later prices scrambled: "
        f"**{'passed, no earlier order changed' if proofs['leak_test_passed'] else 'failed'}**. The account of every day was rebuilt from the list of trades. The largest gap was "
        f"₹{max(m['worst_gap_to_rebuilt_equity_rupees'] for m in runs.values()):.4f}.",
        "Luck test: 1,000 copies of the same rules with all votes moved to random dates. The share of copies with a worse Calmar than ours: "
        + ", ".join(f"{study} {row['calmar']:.0%}" for study, row in proofs["random_dates"].items()) + f", unseen stocks {unseen['random_dates']['calmar']:.0%}. "
        "We would need 95% to call the timing skill. So the votes do not show skill.",
        "## Profit and loss by month and year", *(text for study in runs for text in (f"### {titles[study].strip('*')}", month_table(runs[study])))])
