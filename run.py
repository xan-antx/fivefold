"""Fivefold: python run.py pull | check | test | backtest | v2 | proofs | final | report | today | app | all

pull      download all raw data (needs the internet)
check     look for errors in the saved data
test      run the automatic tests
backtest  run the strategy on development data, and on validation data once the config is frozen
v2        compare V1 with the three V2 versions on 2016-2023 and apply the acceptance rule
v2-proofs run the six proofs for V2 on 2016 to 2023
v2-pull   download the ten new stocks for the fresh V2 test (needs the internet)
v2-final  run the fresh V2 test. It works only once
v3        compare V2 with the four V3 candidates on 2016-2023 and apply the choice rule
v3-check  run the frozen V3 on every past period, and its proofs
old-pull  download 2008-2015 for the test on older years (needs the internet)
old-final run the frozen V3 on 2010-2015. It works only once
v4        run V4 on all years from 2010, with its checks and proofs
rules     the final rules on the ten stocks, with the factor test and all checks
unseen-test  the final rules on ten other stocks. It works only once
xray      write an X-ray file for each of the ten stocks and a dated V4 prediction (needs the internet)
forward   write dated predictions for the next open and score the forward test (needs the internet)
proofs    run the six proofs on 2016 to 2023
final     run the unseen test. It works only once
report    write BACKTEST_REPORT.md and reports/ from the saved results
today     download fresh prices and print today's orders (needs the internet)
bot       run the Telegram bot. Without a token it only shows the message
app       open the Fivefold website at http://localhost:8700
all       check, test, the final rules with their checks, and the report. Offline; never repeats the unseen test
"""
import hashlib
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from fivefold.config import FRESH, OLD, RAW, RESULTS, load_config  # noqa: E402
from fivefold.pipeline import load_json, run_period, save_json, save_run  # noqa: E402

FROZEN = ROOT / "config_frozen.yaml"
FROZEN_HASH = ROOT / "config_frozen.sha256"
FROZEN_V2 = ROOT / "config_v2_frozen.yaml"
FROZEN_V2_HASH = ROOT / "config_v2_frozen.sha256"
FROZEN_V3 = ROOT / "config_v3_frozen.yaml"
FROZEN_V3_HASH = ROOT / "config_v3_frozen.sha256"


def pull():
    from fivefold.download import pull as download
    download(load_config(), RAW)


def check():
    from fivefold.data import check_data
    rows = check_data()
    save_json(rows, RESULTS / "data_checks.json")
    for row in rows:
        if row["status"] != "pass":
            print(f"LOOK  {row['check']}: {row['detail']}")
    print(f"{sum(row['status'] == 'pass' for row in rows)} of {len(rows)} data checks passed without remarks.")


def test():
    """Runs two groups of tests at the same time, to save time."""
    slow = ["tests/test_xray.py", "tests/test_website.py", "tests/test_v4.py", "tests/test_proofs.py"]
    groups = ([f"--ignore={path}" for path in slow], slow)
    running = [subprocess.Popen([sys.executable, "-m", "pytest", "-q", *group], cwd=ROOT, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for group in groups]
    outputs = [process.communicate()[0] for process in running]
    print("".join(output[-3000:] for output in outputs))
    passed = all(process.returncode == 0 for process in running)
    summary = " + ".join(output.strip().splitlines()[-1] for output in outputs)
    save_json({"passed": passed, "summary": summary}, RESULTS / "tests.json")
    if not passed:
        sys.exit("Some tests failed.")


def show(name, metrics):
    print(f"\n{name}: {metrics['period'][0]} to {metrics['period'][1]}")
    for who in ("strategy", "buy_and_hold", "nifty"):
        m = metrics[who]
        print(f"  {who:13} return {m['total_return']:+8.1%}  per year {m['yearly_return']:+6.1%}  "
              f"max drawdown {m['max_drawdown']:6.1%}  Calmar {m['calmar']:.2f}")
    m = metrics["strategy"]
    print(f"  {m['trades']} trades, win rate {m['win_rate']:.0%}, invested {m['average_invested']:.0%} on average, "
          f"{m['pauses']} pauses")


def backtest():
    from fivefold.factors import vote_overlap, vote_summary
    config = load_config()
    names = ["development"] + (["validation"] if FROZEN.exists() else [])
    for name in names:
        run = run_period(config, *config["periods"][name])
        save_run(run, name)
        show(name, run.metrics)
        if name == "development":
            votes = vote_summary(run.signals.factors, *config["periods"][name])
            overlap = vote_overlap(run.signals.factors, *config["periods"][name])
            save_json({"votes": votes.to_dict("index"), "overlap": overlap.to_dict("index")},
                      RESULTS / "factor_votes.json")


def proofs():
    from fivefold.proofs import run_all_proofs
    results = run_all_proofs()
    save_json(results, RESULTS / "proofs.json")
    for row in results["factor_removal"]:
        print(f"without {row['removed']:9} return {row['total_return']:+.1%}  drawdown {row['max_drawdown']:.1%}  "
              f"Calmar {row['calmar']:.2f}  trades {row['trades']}")
    print("leak test passed:", results["leak_test"]["passed"])
    print("luck test percentiles:", results["luck_test"]["percentile"])
    for row in results["cost_stress"]:
        print(f"{row['case']:30} return {row['total_return']:+.1%}  Calmar {row['calmar']:.2f}")
    for row in results["refused_trades"]["rows"]:
        print(row)
    print("trade log checks passed:", results["checks"]["passed"])


def final():
    """The unseen test. It refuses to run twice, or when anything has changed since the freeze."""
    folder = RESULTS / "unseen"
    if (folder / "metrics.json").exists():
        sys.exit("The unseen test has already been run. It will not run again.")
    if not FROZEN.exists():
        sys.exit("Freeze first: config_frozen.yaml does not exist.")
    digest = hashlib.sha256(FROZEN.read_bytes()).hexdigest()
    if digest != FROZEN_HASH.read_text(encoding="utf-8").strip() or load_config() != load_config(FROZEN):
        sys.exit("The config is not the frozen one.")
    test()
    evidence = load_json(RESULTS / "proofs.json")
    if not evidence["leak_test"]["passed"] or not evidence["checks"]["passed"]:
        sys.exit("The leak test or the trade log checks did not pass.")

    if git("status", "--porcelain", "--", "src", "run.py", "config.yaml", FROZEN.name, "data/raw"):
        sys.exit("Commit all code, config and data changes first.")

    config = load_config(FROZEN)
    run = run_period(config, *config["periods"]["unseen"])
    run.metrics.update(config_sha256=digest, commit=git("rev-parse", "HEAD"),
                       run_at=datetime.now().astimezone().isoformat(timespec="seconds"))
    save_run(run, "unseen")
    show("unseen", run.metrics)


def v2():
    from fivefold.v2 import compare_versions
    results, decision = compare_versions()
    for period in ("development", "validation"):
        for name, metrics in results.items():
            m = metrics[period]["strategy"]
            print(f"{period:12} {name:4} return {m['total_return']:+7.1%}  drawdown {m['max_drawdown']:6.1%}  "
                  f"Calmar {m['calmar']:.2f}  trades {m['trades']}")
    print(f"Pick: {decision['pick']}. Accepted: {decision['accepted']}")


def v2_proofs():
    from fivefold.v2 import prove
    results, luck = prove()
    for row in results["factor_removal"]:
        print(f"without {row['removed']:9} return {row['total_return']:+.1%}  Calmar {row['calmar']:.2f}  trades {row['trades']}")
    print("leak test passed:", results["leak_test"]["passed"], "| trade log checks passed:", results["checks"]["passed"])
    for row in results["cost_stress"]:
        print(f"{row['case']:30} return {row['total_return']:+.1%}  Calmar {row['calmar']:.2f}")
    for name, item in {"2016-2023": results["luck_test"], **luck}.items():
        print("luck", name, item["percentile"], "trades", item["our_trades"], round(item["average_random_trades"]))


def git(*words):
    return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def check_v2_freeze():
    """Stops unless V2 was accepted, frozen and committed. Returns the hash of the frozen config."""
    digest = hashlib.sha256(FROZEN_V2.read_bytes()).hexdigest()
    if digest != FROZEN_V2_HASH.read_text(encoding="utf-8").strip():
        sys.exit("The V2 config is not the frozen one.")
    if not load_json(RESULTS / "v2" / "comparison.json")["decision"]["accepted"]:
        sys.exit("V2 was not accepted, so there is no fresh test.")
    if git("status", "--porcelain", "--", "src", "run.py", FROZEN_V2.name, FROZEN_V2_HASH.name):
        sys.exit("Commit the V2 freeze first.")
    return digest


def v2_pull():
    from fivefold.data import check_data
    from fivefold.download import pull_fresh
    check_v2_freeze()
    config = load_config(FROZEN_V2)
    pull_fresh(config)
    config["universe"] = config["fresh_universe"]
    for row in check_data(FRESH, config):
        if row["status"] != "pass":
            print(f"LOOK  {row['check']}: {row['detail']}")


def v2_final():
    """V2 on ten new stocks, then the second look on the old ten. It refuses to run twice."""
    from fivefold.v2 import final_runs
    folder = RESULTS / "v2" / "fresh_stocks" / "unseen"
    if (folder / "metrics.json").exists():
        sys.exit("The fresh V2 test has already been run. It will not run again.")
    digest = check_v2_freeze()
    if git("status", "--porcelain", "--", "data/fresh", "data/raw"):
        sys.exit("Commit the fresh data first.")
    test()
    evidence = load_json(RESULTS / "v2" / "proofs.json")
    if not evidence["leak_test"]["passed"] or not evidence["checks"]["passed"]:
        sys.exit("The V2 leak test or trade log checks did not pass.")
    final_runs({"config_sha256": digest, "commit": git("rev-parse", "HEAD"),
                "run_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    for label in ("fresh_stocks", "second_look"):
        metrics = load_json(RESULTS / "v2" / label / "unseen" / "metrics.json")
        show(label, metrics)


def v3():
    from fivefold.v3 import PERIODS, compare
    rows, decision = compare()
    for period in PERIODS:
        for name, row in rows.items():
            r, worst = row[period], row[period]["worst weekday's return"]
            print(f"{period:12} {name:3} middle return {r['middle return']:+7.1%}  middle Calmar {r['middle Calmar']:5.2f}  "
                  f"worst weekday {worst:+7.1%}  swing {r['swing between weekdays']:.1%}")
    print(f"Pick: {decision['pick']}. Accepted: {decision['accepted']}")


def final_hash():
    digest = hashlib.sha256((ROOT / "config_final.yaml").read_bytes()).hexdigest()
    if digest != (ROOT / "config_final.sha256").read_text(encoding="utf-8").strip():
        sys.exit("The final settings are not the frozen ones.")
    return digest


def save_final(study, metrics, curves, result):
    from fivefold.final import FOLDER
    save_json(metrics, FOLDER / study / "metrics.json")
    curves.rename_axis("date").to_csv(FOLDER / study / "curves.csv", lineterminator="\n")
    result.fills.to_csv(FOLDER / study / "fills.csv", index=False, lineterminator="\n")
    print(f"\n{study}  invested {metrics['average_invested']:.0%}, {metrics['fills']} fills, costs {metrics['fees'] + metrics['slippage']:,.0f}, "
          f"win rate {metrics['win_rate']:.0%}, safety {metrics['safety_events']}, worst planned loss {metrics['worst_planned_loss']:.2%}, "
          f"gap {metrics['worst_gap_to_rebuilt_equity_rupees']:.4f}")
    for name, both in metrics["comparisons"].items():
        m = both["without_interest"]
        print(f"  {name:14} return {m['total_return']:+8.1%}  largest fall {m['max_drawdown']:6.1%}  Calmar {m['calmar']:.2f}")
    print("  checks:", metrics["checks"])


def rules():
    """The final rules on the ten stocks of the app, with the factor test, the leak test and higher costs."""
    from fivefold.final import FOLDER, test_our_ten
    final_hash()
    runs, proofs = test_our_ten()
    for study, run in runs.items():
        save_final(study, *run)
    save_json(proofs, FOLDER / "proofs.json")
    print("\nleak test passed:", proofs["leak_test_passed"])
    for row in proofs["cases"]:
        print(f"{row['period']}  {row['case']:26} {row['total_return']:+8.1%}  fall {row['max_drawdown']:6.1%}  Calmar {row['calmar']:.2f}")
    print(proofs["random_dates"])


def unseen_test():
    """The final rules on ten other stocks, 2024 to 2026. It refuses to run twice."""
    from fivefold.final import FOLDER, unseen_test as run_unseen
    if (FOLDER / "unseen" / "metrics.json").exists():
        sys.exit("The unseen test has already been run. It will not run again.")
    digest, proofs = final_hash(), load_json(FOLDER / "proofs.json")
    if not proofs or not proofs["leak_test_passed"]:
        sys.exit("Run `rules` first. The leak test must pass.")
    if git("status", "--porcelain", "--", "src", "run.py", "config_final.yaml", "config_final.sha256", "data/fresh"):
        sys.exit("Commit all code, settings and data first.")
    test()
    metrics, curves, result, random = run_unseen()
    metrics.update(random_dates=random, config_sha256=digest, commit=git("rev-parse", "HEAD"), run_at=datetime.now().astimezone().isoformat(timespec="seconds"))
    save_final("unseen", metrics, curves, result)
    print("  share of copies on random dates that we beat:", random)


def frozen_v4_hash():
    digest = hashlib.sha256((ROOT / "config_v4_frozen.yaml").read_bytes()).hexdigest()
    if digest != (ROOT / "config_v4_frozen.sha256").read_text(encoding="utf-8").strip():
        sys.exit("The V4 config is not the frozen one.")
    return digest


def v4():
    """V4 on all years, its three checks, and its proofs."""
    from fivefold.v4 import FOLDER, everything
    frozen_v4_hash()
    runs, proofs = everything()
    for period, (metrics, curves, result) in runs.items():
        folder = FOLDER / period
        save_json(metrics, folder / "metrics.json")
        curves.rename_axis("date").to_csv(folder / "curves.csv", lineterminator="\n")
        result.fills.to_csv(folder / "fills.csv", index=False, lineterminator="\n")
        result.decisions.to_csv(folder / "decisions.csv", index=False, lineterminator="\n", float_format="%.6g")
        print(f"\n{period}  invested {metrics['average_invested']:.0%}, {metrics['fills']} fills, costs "
              f"{metrics['fees'] + metrics['slippage']:,.0f}, levels broken {metrics['levels_broken']}, "
              f"gap to rebuilt equity {metrics['worst_gap_to_rebuilt_equity_rupees']:.4f}")
        for name, both in metrics["comparisons"].items():
            m = both["without_interest"]
            print(f"  {name:14} return {m['total_return']:+8.1%}  max drawdown {m['max_drawdown']:6.1%}  Calmar {m['calmar']:.2f}")
        print("  checks:", metrics["checks"])
    save_json(proofs, FOLDER / "proofs.json")
    print("\nleak test passed:", proofs["leak_test_passed"])
    for row in proofs["without_one_rule"]:
        print(f"{row['period']}  {row['case']:38} {row['total_return']:+8.1%}  drawdown {row['max_drawdown']:6.1%}  Calmar {row['calmar']:.2f}")
    print(proofs["moved_signals"])


def xray():
    from fivefold.live import refresh_and_predict
    refresh_and_predict(final_hash())


def frozen_v3_hash():
    digest = hashlib.sha256(FROZEN_V3.read_bytes()).hexdigest()
    if digest != FROZEN_V3_HASH.read_text(encoding="utf-8").strip():
        sys.exit("The V3 config is not the frozen one.")
    return digest


def v3_check():
    """The frozen V3 on every period, its proofs, and a rough range for the next year."""
    from fivefold.v3 import next_year_range, prove, run_frozen
    frozen_v3_hash()
    for period in ("development", "validation", "unseen"):
        show("already seen: " + period, run_frozen(period))
    results, luck = prove()
    print("\nleak test passed:", results["leak_test"]["passed"], "| trade log checks passed:", results["checks"]["passed"])
    for row in results["factor_removal"] + results["cost_stress"]:
        print(f"{row.get('case') or 'without ' + row['removed']:30} return {row['total_return']:+.1%}  Calmar {row['calmar']:.2f}")
    for name, item in {"2016-2023": results["luck_test"], **luck}.items():
        print("luck", name, item["percentile"], "trades", item["our_trades"], round(item["average_random_trades"]))
    print(next_year_range())


def old_pull():
    from fivefold.data import check_data
    from fivefold.download import pull_old
    frozen_v3_hash()
    config = load_config(FROZEN_V3)
    pull_old(config)
    for row in check_data(OLD, config):
        if row["status"] != "pass":
            print(f"LOOK  {row['check']}: {row['detail']}")


def old_final():
    """The frozen V3 on 2010-2015. It refuses to run twice."""
    from fivefold.v3 import old_years
    if (RESULTS / "v3" / "old" / "metrics.json").exists():
        sys.exit("The 2010-2015 test has already been run. It will not run again.")
    digest = frozen_v3_hash()
    if git("status", "--porcelain", "--", "src", "run.py", "data", FROZEN_V3.name):
        sys.exit("Commit all code and data first.")
    test()
    metrics, luck = old_years({"config_sha256": digest, "commit": git("rev-parse", "HEAD"),
                               "run_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    show("frozen V3 on years before its design", metrics)
    print("  same stocks, same cash share:", metrics["comparisons"]["same_exposure"]["without_interest"])
    print("  share of random strategies beaten:", luck["percentile"])


def forward():
    from fivefold.live import forward as run_forward
    run_forward({"V3": frozen_v3_hash(), "V2": hashlib.sha256(FROZEN_V2.read_bytes()).hexdigest()})


def report():
    from fivefold.export import export_all
    from fivefold.report import write_report
    from fivefold.report_final import final_sections
    from fivefold.report_v2 import v2_sections, v3_sections
    write_report(ROOT / "BACKTEST_REPORT.md", final_sections() + "\n\n" + v3_sections() + "\n\n" + v2_sections())
    export_all()
    print("Wrote BACKTEST_REPORT.md and reports/")


def today():
    from fivefold.orders import daily_message
    xray()
    print("\n" + daily_message())


def bot():
    from fivefold.telegram import run
    run(xray)


def app():
    from website.server import run
    run(xray)


def everything():
    for step in (check, test, rules, report):
        print(f"\n=== {step.__name__} ===")
        step()


COMMANDS = {"pull": pull, "check": check, "test": test, "backtest": backtest, "proofs": proofs,
            "final": final, "v2": v2, "v2-proofs": v2_proofs, "v2-pull": v2_pull, "v2-final": v2_final,
            "v3": v3, "v3-check": v3_check, "old-pull": old_pull, "old-final": old_final, "v4": v4, "rules": rules, "unseen-test": unseen_test, "xray": xray, "forward": forward, "report": report, "today": today, "bot": bot, "app": app, "all": everything}

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # so that the rupee sign prints on Windows
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]]()
