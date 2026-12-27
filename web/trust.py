"""The Trust Centre: turns the saved proofs into pass or fail, or into helped, weak or did not help."""
import hashlib

from fivefold.config import RESULTS, ROOT
from fivefold.pipeline import load_json

from .saved import read_run, same_cash_share
from .settings import SITE, config_for, pick

HELPED, WEAK, NOT = "helped", "weak", "did not help"
FACTOR_NAMES = {"trend": "Trend", "strength": "Relative strength", "delivery": "Delivery", "fear": "Fear", "panic": "Crowd Panic"}


def percent(value, digits=1):
    return f"{value:+.{digits}%}".replace("-", "\u2212")


def join(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def factor_word(change):
    return HELPED if change >= SITE["verdicts"]["factor_helped"] else WEAK if change > 0 else NOT


def factor_removal(rows):
    """Each factor is removed once. If the Calmar ratio falls without it, it helped."""
    normal, table = rows[0], []
    for row in rows[1:]:
        table.append({**row, "name": FACTOR_NAMES[row["removed"]], "word": factor_word(row["calmar_change"])})
    groups = {word: [row["name"] for row in table if row["word"] == word] for word in (HELPED, WEAK, NOT)}
    verbs = {HELPED: "clearly helped", WEAK: "helped only a little", NOT: "made the result worse"}
    parts = [f"{join(names)} {verbs[word]}" for word, names in groups.items() if names]
    good = len(groups[HELPED])
    word = HELPED if good == len(table) else NOT if not good and len(groups[NOT]) >= len(table) / 2 else WEAK
    return {"word": word, "sentence": "; ".join(parts) + ".", "normal": normal, "rows": table,
            "cutoff": SITE["verdicts"]["factor_helped"]}


def bins(values, ours, count=40):
    """A histogram of the random strategies' returns, ready to draw."""
    low, high = min(*values, ours), max(*values, ours)
    width = (high - low) / count
    heights = [0] * count
    for value in values:
        heights[min(count - 1, int((value - low) / width))] += 1
    top = max(heights)
    return {"bars": [{"from": low + n * width, "to": low + (n + 1) * width, "count": height, "height": height / top}
                     for n, height in enumerate(heights)],
            "ours": ours, "place": (ours - low) / (high - low), "low": low, "high": high,
            "zero": (0 - low) / (high - low) if low < 0 < high else None}


def luck_word(share):
    return HELPED if share >= SITE["verdicts"]["luck_helped"] else WEAK if share >= SITE["verdicts"]["luck_weak"] else NOT


def more_files(items):
    """Extra result files of one version, listed in site.yaml: [(description, content)]."""
    found = []
    for item in items:
        content = load_json(RESULTS / item["file"])
        found.append((item, content[item["key"]] if "key" in item else content))
    return found


def luck(proof, others):
    """The main test decides the word when there is one, because the older years were used to choose the rules."""
    rows = [{"name": "2016-2023, used to choose the rules", **proof}] + [{"name": item["name"], **content} for item, content in others]
    judge, where = next(((content, item["judge"]) for item, content in others if "judge" in item), (rows[0], "It"))
    rank, need = judge["percentile"]["calmar"], SITE["verdicts"]["luck_helped"]
    return {"word": luck_word(rank), "need": need,
            "sentence": f"{where} beat {rank:.1%} of {judge['strategies']:,} random strategies on the Calmar ratio. We ask for {need:.0%} before calling it skill.",
            "rows": [{"name": row["name"], "word": luck_word(row["percentile"]["calmar"]), "percentile": row["percentile"],
                      "ours": row["ours"], "median": row["random_median"], "strategies": row["strategies"], "trades": row["our_trades"],
                      "histogram": bins(row["random_returns"], row["ours"]["total_return"])} for row in rows]}


def cost_stress(rows):
    normal, worst = rows[0], min(rows, key=lambda row: row["total_return"])
    kept = worst["total_return"] / normal["total_return"]
    word = NOT if worst["total_return"] < 0 else HELPED if kept >= SITE["verdicts"]["cost_kept"] else WEAK
    names = {"costs x1": "Normal costs", "costs x2": "Double costs", "costs x3": "Triple costs", "signals acted on one day late": "One day late"}
    top = max(abs(row["total_return"]) for row in rows)
    return {"word": word, "rows": [{**row, "name": names.get(row["case"], row["case"]), "bar": row["total_return"] / top} for row in rows],
            "sentence": f"The return falls from {percent(normal['total_return'])} to {percent(worst['total_return'])} in the hardest case, "
                        f"{names.get(worst['case'], worst['case']).lower()}."}


def refused(data):
    rows = {row["group"]: row for row in data["rows"]}
    taken, blocked = rows["taken by the strategy, same exit rules"], rows["all refused"]
    better = [name.removeprefix("refused: ") for name, row in rows.items()
              if name.startswith("refused: ") and row["average_return"] > taken["average_return"]]
    word = NOT if blocked["average_return"] >= taken["average_return"] else WEAK if better else HELPED
    sentence = (f"Blocked trades would have made {percent(blocked['average_return'], 2)} on average, against "
                f"{percent(taken['average_return'], 2)} for the trades we took.")
    if better:
        sentence += f" But {len(better)} kind{'s' if len(better) > 1 else ''} of blocked trade would have done better."
    return {"word": word, "sentence": sentence, "refused_days": data["refused_days"],
            "rows": [{**row, "name": row["group"].removeprefix("refused: ").capitalize(), "better": row["group"].removeprefix("refused: ") in better}
                     for row in data["rows"]]}


def leak(proof):
    changed = [row for row in proof["dates"] if row["cut"] or row["scrambled"]]
    count = len(proof["dates"])
    return {"passed": proof["passed"], "dates": proof["dates"],
            "sentence": f"We cut the future off, and separately scrambled it, on {count} random dates. " +
                        ("No earlier decision changed." if proof["passed"] else f"Earlier decisions changed on {len(changed)} dates.")}


def trade_log_rows(parts):
    """One line per check. A failure in any test is named."""
    failed = {}
    for part in parts:
        for row in part["trade_log"]:
            failed.setdefault(row["check"], []).extend([part["name"]] if row["status"] != "pass" else [])
    where = f"in all {len(parts)} tests" if len(parts) > 1 else parts[0]["name"]
    return [{"check": name, "status": "fail" if bad else "pass", "where": f"failed in {join(bad)}" if bad else where}
            for name, bad in failed.items()]


def checks(proof, others):
    """The trade log checks and data checks, on 2016-2023 and on the final tests."""
    parts = [{"name": "2016-2023", **proof}] + [{"name": item["name"], **content} for item, content in others]
    passed = all(part["passed"] for part in parts)
    remarks = [{**row, "where": part["name"]} for part in parts for row in part["data"] if row["status"] != "pass"]
    seen = {(row["check"], row.get("detail")): row for row in remarks}
    gap = max(part["equity_gap_rupees"] for part in parts)
    return {"passed": passed, "gap": gap, "remarks": list(seen.values()), "data_checks": sum(len(part["data"]) for part in parts),
            "rows": trade_log_rows(parts),
            "sentence": f"The trade log rebuilds the final account to within ₹{gap:.2f}, and every trade was checked against the prices."
                        if passed else "At least one trade log check failed."}


def frozen(version):
    """Compares the frozen config with its saved SHA-256 now, while the page loads."""
    setup = pick("versions", version)
    digest = hashlib.sha256((ROOT / setup["config"]).read_bytes()).hexdigest()
    return {"passed": digest == (ROOT / setup["hash"]).read_text(encoding="utf-8").strip(), "sha256": digest, "file": setup["config"]}


def result_line(name):
    """The honest result, with the numbers that matter most."""
    metrics, setup = read_run(name)[0], SITE["runs"][name]
    ours, held, nifty = metrics["strategy"], metrics["buy_and_hold"], metrics["nifty"]
    ahead = ours["total_return"] > held["total_return"]
    word = "made" if ours["total_return"] >= 0 else "lost"
    calmer = ours["max_drawdown"] < held["max_drawdown"]
    mix = same_cash_share(name, metrics)
    return {"run": name, "short": setup["short"], "tag": setup["tag"], "note": setup["note"], "ahead": ahead,
            "sentence": f"{SITE['versions'][setup['version']]['name']} {word} {abs(ours['total_return']):.1%}. "
                        f"Holding the same ten stocks made {held['total_return']:.1%}.",
            "second": ("Its largest fall was smaller, " if calmer else "Its largest fall was not smaller, ")
                      + f"{ours['max_drawdown']:.1%} against {held['max_drawdown']:.1%}"
                      + f". Holding those stocks with the same share in cash fell {mix['max_drawdown']:.1%} and made {percent(mix['total_return'])}.",
            "invested": ours["average_invested"], "ours": ours, "held": held, "nifty": nifty, "mix": mix,
            "record": {key: metrics[key] for key in ("run_at", "commit", "config_sha256") if key in metrics}}


# V4 --------------------------------------------------------------------------------------------
RULES = {"no half sale when the level breaks": "Selling half when the level breaks", "no fear rule": "Owning a little more when fear is high",
         "no dip rule": "Owning more on a dip in an uptrend", "no delivery rule": "Following delivery"}


def rules_removed(rows):
    """Each V4 rule is switched off in each period. It helped a period if the Calmar ratio is lower without it."""
    normal = {row["period"]: row for row in rows if row["case"] == "V4"}
    table = []
    for case, name in RULES.items():
        cells = [{**row, "calmar_change": normal[row["period"]]["calmar"] - row["calmar"],
                  "return_change": normal[row["period"]]["total_return"] - row["total_return"]} for row in rows if row["case"] == case]
        helped = sum(cell["calmar_change"] > 0 for cell in cells)
        word = NOT if helped < len(cells) / 2 else HELPED if all(factor_word(cell["calmar_change"]) == HELPED for cell in cells) else WEAK
        table.append({"name": name, "word": word, "helped": helped, "cells": cells})
    half = table[0]
    word = HELPED if all(row["word"] == HELPED for row in table) else NOT if all(row["word"] == NOT for row in table) else WEAK
    lost = min(cell["return_change"] for cell in half["cells"])
    return {"word": word, "rows": table, "periods": list(normal), "normal": list(normal.values()),
            "sentence": f"No rule clearly helped in every period. Selling half at a broken level cost up to {abs(lost) * 100:.0f} points of return, "
                        "but made the largest fall smaller in every period." if word != HELPED and half_is_calmer(half, normal) else
                        "The table shows what each rule added in each period."}


def half_is_calmer(half, normal):
    return all(normal[cell["period"]]["max_drawdown"] < cell["max_drawdown"] for cell in half["cells"])


def moved_signals(data):
    """V4 against copies of itself with the signals on random dates."""
    rows = [{"name": name, "word": luck_word(row["share_beaten_calmar"]), **row} for name, row in data.items()]
    worst, need = min(row["share_beaten_calmar"] for row in rows), SITE["verdicts"]["luck_helped"]
    return {"word": luck_word(worst), "rows": rows, "need": need,
            "sentence": f"Copies of V4 with the signals on random dates did about as well. V4 beat {join([f'{row['share_beaten_calmar']:.0%}' for row in rows])} "
                        f"of them on the Calmar ratio. We ask for {need:.0%} before calling it skill."}


def forward_test(folder):
    """Predictions that were saved before the market opened, and the score so far."""
    files = sorted(folder.glob("after_*.json"))
    if not files:
        return None
    last = load_json(files[-1])
    return {"count": len(files), "written_at": last["written_at"], "uses_data_until": last["uses_data_until"], "start": last["forward_start"],
            "sha256": last["config_sha256"], "file": f"forward/v4/{files[-1].name}", "places": last["places"], "score": load_json(folder / "score.json")}


def trust_places(version, setup, proofs):
    runs = {SITE["runs"][name]["short"]: (name, read_run(name)[0]) for name in SITE["runs"] if SITE["runs"][name]["version"] == version}
    marks = [{"name": check, "cells": [{"period": period, "passed": metrics["checks"][check]} for period, (_, metrics) in runs.items()]}
             for check in next(iter(runs.values()))[1]["checks"]]
    passed = sum(cell["passed"] for row in marks for cell in row["cells"])
    total = sum(len(row["cells"]) for row in marks)
    gap = max(metrics["worst_gap_to_rebuilt_equity_rupees"] for _, metrics in runs.values())
    low = min(metrics["lowest_cash"] for _, metrics in runs.values())
    worst = min(metrics["targets"]["worst_month"] for _, metrics in runs.values())
    risk = config_for(version)["risk"]
    below = sum(metrics["targets"]["months_below_loss_limit"] for _, metrics in runs.values())
    months = sum(metrics["targets"]["months"] for _, metrics in runs.values())
    return {"version": version, "kind": "places", "file": f"results/{setup['proofs']}", "frozen": frozen(version),
            "tests": load_json(RESULTS / "tests.json"),
            "periods": [{"run": name, "period": period, "ours": metrics["strategy"], "held": metrics["buy_and_hold"], "mix": metrics["same_exposure"],
                         "nifty": metrics["nifty"]} for period, (name, metrics) in runs.items()],
            "marks": {"rows": marks, "passed": passed, "total": total, "word": HELPED if passed == total else WEAK if passed >= total / 2 else NOT},
            "leak": leak({"passed": proofs["leak_test_passed"], "dates": proofs["leak_test"]}),
            "rebuilt": {"passed": gap < 1 and low >= 0, "sentence": f"Every day of the account was rebuilt from the list of buys and sales, to within ₹{gap:.2f}. Cash never fell below zero."
                        if gap < 1 and low >= 0 else f"The rebuilt account differs by up to ₹{gap:,.2f}."},
            "rules": rules_removed(proofs["without_one_rule"]), "signals": moved_signals(proofs["moved_signals"]),
            "limits": {"worst_month": worst, "below": below, "months": months, "limit": risk["month_loss_limit"],
                       "sentence": f"V4 has a level for each stock, but no limit for the whole account. Its worst month was {percent(worst)}, and "
                                   f"{below} of {months} months were at {percent(risk['month_loss_limit'], 0)} or worse."},
            "forward": forward_test(ROOT / "forward" / "v4")}


def trust(version):
    setup = pick("versions", version)
    proofs = load_json(RESULTS / setup["proofs"])
    if proofs is None:
        return None
    if setup["kind"] == "places":
        return trust_places(version, setup, proofs)
    return {"version": version, "kind": "votes", "result": result_line(setup["headline_run"]), "file": f"results/{setup['proofs']}",
            "frozen": frozen(version), "tests": load_json(RESULTS / "tests.json"),
            "leak": leak(proofs["leak_test"]), "checks": checks(proofs["checks"], more_files(setup.get("checks", []))),
            "factors": factor_removal(proofs["factor_removal"]), "luck": luck(proofs["luck_test"], more_files(setup.get("luck", []))),
            "costs": cost_stress(proofs["cost_stress"]), "refused": refused(proofs["refused_trades"])}
