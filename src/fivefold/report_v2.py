"""The V2 part of BACKTEST_REPORT.md. Every number comes from a file in results/v2/."""
import pandas as pd

from .config import RESULTS
from .export import RUNS, WHO, luck_rows
from .metrics import period_returns
from .pipeline import load_json
from .report import pct, rupees, table

V2 = RESULTS / "v2"
HEAD = ["Total return", "Yearly return", "Maximum drawdown", "Calmar"]


def cells(numbers):
    return [pct(numbers["total_return"]), pct(numbers["yearly_return"]), f"-{numbers['max_drawdown']:.1%}", f"{numbers['calmar']:.2f}"]


def with_and_without(folder):
    comparisons = load_json(V2 / folder / "metrics.json")["comparisons"]
    rows = []
    for who, name in WHO.items():
        plain, interest = comparisons[who]["without_interest"], comparisons[who]["with_interest"]
        rows.append([name] + cells(plain) + [pct(interest["total_return"]), f"-{interest['max_drawdown']:.1%}", f"{interest['calmar']:.2f}"])
    return table(["What"] + HEAD + ["Return with interest", "Drawdown with interest", "Calmar with interest"], rows)


def four_versions(period):
    rows = []
    for name in ("V1", "A", "B", "A_and_B"):
        metrics = load_json(V2 / name / period / "metrics.json")
        m, extra = metrics["strategy"], metrics["comparisons"]["strategy"]["with_interest"]
        rows.append([name.replace("_and_", "+")] + cells(m) + [m["trades"], rupees(m["fees"] + m["slippage"]), f"{m['average_invested']:.0%}",
                                                                pct(extra["total_return"]), f"{extra['calmar']:.2f}"])
    return table(["Version"] + HEAD + ["Trades", "Costs", "Invested", "Return with interest", "Calmar with interest"], rows)


def exits_table(exits):
    return table(["Exit", "Trades", "Profit after costs", "Average return", "Win rate", "Sessions held, middle one"],
                 [[name, e["trades"], rupees(e["profit_after_costs"]), pct(e["average_return"], 2), f"{e['win_rate']:.0%}",
                   f"{e['median_sessions']:.0f}"] for name, e in exits.items()])


def diagnosis():
    d = load_json(V2 / "diagnosis_v1.json")
    factors = [[name, vote, x["trades"], rupees(x["profit_after_costs"]), pct(x["average_return"], 2), f"{x['win_rate']:.0%}"]
               for name, votes in d["profit_by_factor_vote_at_entry"].items() for vote, x in votes.items()]
    tight, normal = d["bought_with_a_tight_stop"], d["bought_with_a_normal_stop"]
    stops = table(["Case", "Total return", "Maximum drawdown", "Calmar", "Trades"],
                  [[r["case"], pct(r["total_return"]), f"-{r['max_drawdown']:.1%}", f"{r['calmar']:.2f}", r["trades"]]
                   for r in d["how_the_stop_was_chosen"]])
    return "\n\n".join([
        "## Why V1 is weak, 2016-2023 only",
        table(["Measure", "V1"], [
            ["Traded per year, compared with the account", f"{d['turnover_per_year']:.1f} times"],
            ["Trades per year", f"{d['trades_per_year']:.0f}"],
            ["Costs", f"{rupees(d['costs']['total'])}, or {d['costs']['per_year_share_of_account']:.1%} of the account each year"],
            ["Profit before and after costs", f"{rupees(d['profit_before_costs'])} and {rupees(d['profit_after_costs'])}"],
            ["Average cash", f"{d['average_cash_share']:.0%}"],
            ["Average size of one position", f"{d['average_position_share']:.1%} of the account"],
            ["Return of the same stocks, held", pct(d["held_total_return"])]]),
        "Reason for every exit:", exits_table(d["exits"]),
        "Profit by the vote each factor gave on the day of the buy. One trade counts once for every factor, so do not add the factors up.",
        table(["Factor", "Vote", "Trades", "Profit after costs", "Average return", "Win rate"], factors),
        f"After a month reaches +1.5%, the stop tightens to 1 x ATR, and new buys start with that tight stop too. "
        f"Those {tight['trades']} buys lost {rupees(-tight['profit_after_costs'])} in total. The other {normal['trades']} buys made "
        f"{rupees(normal['profit_after_costs'])}. This rule was not changed in V2, because it was not on the list of allowed changes.",
        f"After a stop, the stock was {pct(d['average_move_20_sessions_after_a_stop'])} higher on average 20 sessions later.",
        f"**Bug check: none found.** Trades that broke a rule: {d['bug_checks']['trades that broke a rule']}. Stops that differ from "
        f"an independent rebuild: {d['bug_checks']['stops that differ from an independent rebuild']}.",
        "How the 4 x ATR stop was chosen: these cases were written down first and run on 2016-2021 only. The highest Calmar won.", stops])


def v2_sections():
    decision, facts, proofs = (load_json(V2 / f"{name}.json") for name in ("comparison", "facts", "proofs"))
    decision, fresh = decision["decision"], facts["fresh_stocks"]
    record = load_json(V2 / "fresh_stocks" / "unseen" / "metrics.json")
    checks = [[name, f"{c['V1']:.3f}", f"{c[decision['pick']]:.3f}", "yes" if c["better"] else "no"] for name, c in decision["checks"].items()]
    luck = [[row["version"], row["stocks"], row["period"], f"{row['share_beaten_calmar']:.1%}", f"{row['share_beaten_total_return']:.1%}",
             f"{row['share_beaten_max_drawdown']:.1%}"] for row in luck_rows() if not row["interest_on_cash"]]
    removal = [[r["removed"], pct(r["total_return"]), f"{r['calmar']:.2f}", "" if r["removed"] == "nothing" else "yes" if r["helped_calmar"] else "no"]
               for r in proofs["factor_removal"]]
    return "\n\n".join([
        "# Part 3: an older version, V2",
        "**Open statement.** V1's result for 2024-2026 was already known when V2 was designed. No 2024-2026 number was used to choose "
        "V2. The rules for choosing were committed before any V2 version was run (`docs/older-versions/V2_PLAN.md`).",
        "**V2 is V1 with two changes.** A: decide once a week. B: factors 1 to 3 choose the stock, factors 4 and 5 only set the size.",
        "**Interest** means the RBI repo rate minus 1 percentage point on idle cash. It is shown apart. It is not trading skill.",
        "## The main V2 test: ten new stocks, 2024-2026, run once", with_and_without(RUNS["v2_fresh_test"][4]),
        f"Limit of this test: the stocks are new, but the market period is the same. Run at {record['run_at']} on commit "
        f"`{record['commit'][:10]}`, frozen config SHA-256 `{record['config_sha256']}`.",
        f"Profit before costs was {rupees(fresh['profit_before_costs'])}, costs were {rupees(fresh['costs'])}, so the result was "
        f"{rupees(fresh['profit_after_costs'])}. An independent rebuild found {fresh['stops_that_differ_from_a_rebuild']} different stops and "
        f"{fresh['trades_that_broke_a_rule']} broken rules.",
        exits_table(fresh["exits"]),
        "Profit by stock: " + ", ".join(f"{stock} {rupees(value)}" for stock, value in fresh["profit_by_stock"].items()) + ".",
        "## Original ten stocks, 2024-2026: V2 is a second look, not unseen", "V2:", with_and_without(RUNS["v2_second_look"][4]),
        "V1, replayed only to add the interest figures:", with_and_without(RUNS["v1_unseen"][4]),
        "## How V2 was chosen", "### Development 2016-2021", four_versions("development"), "### Validation 2022-2023", four_versions("validation"),
        f"Picked on development: **{decision['pick']}**. It had to beat V1 on all four checks, without interest:",
        table(["Check", "V1", decision["pick"], "Better?"], checks),
        f"**Accepted: {'yes' if decision['accepted'] else 'no'}.** The validation win is small.",
        "V2 against every comparison, development:", with_and_without("A_and_B/development"),
        "V2 against every comparison, validation:", with_and_without("A_and_B/validation"),
        "## V2 proofs", f"Leak test, 30 dates: **{'passed' if proofs['leak_test']['passed'] else 'failed'}**. Trade-log checks: "
        f"**{'passed' if proofs['checks']['passed'] else 'failed'}**.",
        "Luck test: the share of 1,000 random strategies that did worse than ours. We ask for 95% on Calmar before calling it skill.",
        table(["Version", "Stocks", "Period", "Calmar", "Return", "Drawdown"], luck),
        "Factor removal, 2016-2023:", table(["Removed", "Total return", "Calmar", "Did the factor help?"], removal),
        "Cost stress, 2016-2023:", table(["Case", "Total return", "Maximum drawdown", "Calmar"],
                                         [[r["case"], pct(r["total_return"]), f"-{r['max_drawdown']:.1%}", f"{r['calmar']:.2f}"] for r in proofs["cost_stress"]]),
        diagnosis()])


def old_years_text():
    """The single run of the frozen V3 on 2010-2015, judged by the two conditions in docs/older-versions/OLD_YEARS_PLAN.md."""
    folder = RESULTS / "v3" / "old"
    metrics, luck, checks = (load_json(folder / f"{name}.json") for name in ("metrics", "luck", "checks"))
    m, compared = metrics["strategy"], metrics["comparisons"]
    curves = pd.read_csv(folder / "curves.csv", parse_dates=["date"]).set_index("date")
    years = period_returns(curves, 1_000_000, "YE")
    beats_mix = m["calmar"] > compared["same_exposure"]["without_interest"]["calmar"]
    beats_luck = luck["percentile"]["calmar"] >= 0.95
    return "\n\n".join([
        "## The test on 2010-2015: years before the design, run once",
        "The plan was committed before the data was downloaded (`docs/older-versions/OLD_YEARS_PLAN.md`). No rule was changed. Crowd Panic could not vote, "
        "because Wikipedia data starts later. The ten stocks were chosen today, so all results here are flattered, also those of holding.",
        with_and_without("../v3/old"),
        f"{m['trades']} trades, win rate {m['win_rate']:.0%}, {m['average_invested']:.0%} invested on average, costs "
        f"{rupees(m['fees'] + m['slippage'])}, {m['pauses']} pauses. Months at +1.5% or more: {m['months_target_hit']} of {m['months']}. "
        f"Years at +18% or more: {m['years_target_hit']} of {m['years']}. Trades that lost more than 1%: {m['trades_losing_over_1pct']}.",
        table(["Year", "V3", "Same stocks, held", "Same stocks, same cash share", "Nifty 50"],
              [[end.year] + [pct(row[name]) for name in ("strategy", "buy_and_hold", "same_exposure", "nifty")] for end, row in years.iterrows()]),
        f"Share of 1,000 random strategies beaten: {luck['percentile']['calmar']:.1%} on Calmar, {luck['percentile']['total_return']:.1%} on "
        f"return, {luck['percentile']['max_drawdown']:.1%} on drawdown.",
        table(["Condition written down first", "Met?"], [
            ["Better Calmar than the same stocks with the same cash share", "yes" if beats_mix else "no"],
            ["Better Calmar than 95% of random strategies", "yes" if beats_luck else "no"]]),
        f"**V3 is {'supported' if beats_mix and beats_luck else 'not supported'} by this test.** Trade-log checks: "
        f"{'passed' if checks['passed'] else 'failed'}. Run at {metrics['run_at']} on commit `{metrics['commit'][:10]}`."])


def v3_sections():
    """The V3 part of the report, from results/v3/."""
    folder = RESULTS / "v3"
    choice, seen = load_json(folder / "comparison.json"), load_json(folder / "swing_2024_2026.json")
    future, proofs = load_json(folder / "next_year_range.json"), load_json(folder / "proofs.json")

    def swing(name, period, row):
        worst, best = row["worst weekday's return"], row["best weekday's return"]
        return [name, period, pct(row["middle return"]), f"{row['middle Calmar']:.2f}", pct(worst), pct(best),
                f"{row['swing between weekdays'] * 100:.1f} points", f"{row['middle trades']:.0f}", rupees(row["middle costs"])]
    rows = [swing(name, title, periods[key]) for key, title in (("development", "2016-2021"), ("validation", "2022-2023"))
            for name, periods in choice["summary"].items()]
    rows += [swing(name, "2024-2026, already seen", periods["unseen"]) for name, periods in seen.items()]
    parts = ["# Part 2: an older version, V3: a steadier rule for the original ten stocks",
             "V3 is candidate S4 in `docs/older-versions/V3_PLAN.md`. The plan was committed before any run. It was designed on 2016-2023, and "
             "2024-2026 was already known. Its real tests are 2010-2015, below, and the forward test in `forward/`.",
             old_years_text(),
             "## How much does the result depend on the weekday of the decision?",
             "The same rules, decided on each of the five weekdays. A big swing means that luck decides a lot.",
             table(["Version", "Period", "Middle return", "Middle Calmar", "Worst weekday", "Best weekday", "Swing", "Trades", "Costs"], rows),
             f"Picked: **{choice['decision']['pick']}**. Checks passed against V2: "
             f"{sum(c['better'] for c in choice['decision']['checks'])} of {len(choice['decision']['checks'])}.",
             "## The frozen V3, decided on Fridays"]
    for period, title in (("development", "2016-2021, used to choose"), ("validation", "2022-2023, used to accept"),
                          ("unseen", "2024-2026, already seen, not a test")):
        parts += [f"### {title}", with_and_without(f"../v3/{period}")]
    parts += ["## V3 proofs", f"Leak test: **{'passed' if proofs['leak_test']['passed'] else 'failed'}**. Trade-log checks: "
              f"**{'passed' if proofs['checks']['passed'] else 'failed'}**. The luck test for V3 is in the next part, with the others.",
              table(["Case, 2016-2023", "Total return", "Calmar"], [[r.get("case") or "without " + r["removed"], pct(r["total_return"]), f"{r['calmar']:.2f}"]
                                                                   for r in proofs["factor_removal"] + proofs["cost_stress"]]),
              "## A rough range for the next 12 months",
              "Past days from 2016-2026 were redrawn in blocks of 20, 5,000 times. It assumes the future behaves like the past, and most of "
              "those years were used to choose V3, so it is probably too hopeful. It is not a forecast.",
              table(["What", "Bad year, 1 in 10", "Middle year", "Good year, 1 in 10", "Chance of a loss", "Bad largest fall, 1 in 10"],
                    [[WHO[name], pct(r["bad year (1 in 10)"]), pct(r["middle year"]), pct(r["good year (1 in 10)"]), f"{r['chance of a loss']:.0%}",
                      f"-{r['bad largest fall (1 in 10)']:.1%}"] for name, r in future.items()])]
    return "\n\n".join(parts)
