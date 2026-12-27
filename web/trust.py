"""The Trust Centre: turns the saved proofs into pass or fail, or into helped, weak or did not help."""
import hashlib

from fivefold.config import RESULTS, ROOT
from fivefold.pipeline import load_json

from .saved import read_run, same_cash_share
from .settings import SITE, pick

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


def luck(proof, periods, final):
    """The final test decides the word when there is one, because the older years were used to choose the rules."""
    rows = [{"name": "2016-2023, used to choose the rules", **proof}]
    if periods:
        rows.append({"name": "2022-2023 alone, used to accept V2", **periods["validation"]})
    if final:
        rows += [{"name": "Ten new stocks, 2024-2026: the main test", **final["fresh_stocks"]},
                 {"name": "Original ten, 2024-2026: second look, not unseen", **final["second_look"]}]
    judge = next(row for row in rows if "main test" in row["name"]) if final else rows[0]
    rank, need = judge["percentile"]["calmar"], SITE["verdicts"]["luck_helped"]
    where = "On the ten new stocks, it" if final else "It"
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


def checks(proof, final):
    """The trade log checks and data checks, on 2016-2023 and on the final tests."""
    parts = [{"name": "2016-2023", **proof}] + [{"name": name, **final[key]} for key, name in
                                              (("fresh_stocks", "Ten new stocks, 2024-2026"), ("second_look", "Original ten, 2024-2026")) if final]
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


def trust(version):
    setup = pick("versions", version)
    proofs = load_json(RESULTS / setup["proofs"])
    if proofs is None:
        return None
    luck_final = load_json(RESULTS / setup["luck_final"]) if "luck_final" in setup else None
    luck_periods = load_json(RESULTS / setup["luck_periods"]) if "luck_periods" in setup else None
    checks_final = load_json(RESULTS / setup["checks_final"]) if "checks_final" in setup else None
    return {"version": version, "result": result_line(setup["headline_run"]), "file": f"results/{setup['proofs']}",
            "frozen": frozen(version), "tests": load_json(RESULTS / "tests.json"),
            "leak": leak(proofs["leak_test"]), "checks": checks(proofs["checks"], checks_final),
            "factors": factor_removal(proofs["factor_removal"]), "luck": luck(proofs["luck_test"], luck_periods, luck_final),
            "costs": cost_stress(proofs["cost_stress"]), "refused": refused(proofs["refused_trades"])}
