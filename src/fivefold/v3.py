"""V3: four candidates for a steadier rule, judged by the rule in V3_PLAN.md."""
from .config import RESULTS, ROOT, changed, load_config
from .pipeline import save_json
from .robust import sweep

FOLDER = RESULTS / "v3"
PERIODS = ("development", "validation")
MEASURES = {"middle return": ("total_return", "median"), "middle Calmar": ("calmar", "median"),
            "worst weekday's return": ("total_return", "min"), "worst weekday's Calmar": ("calmar", "min")}


def candidates():
    """V2 and the four candidates. Each candidate adds one change to the one before."""
    v2 = load_config(ROOT / "config_v2_frozen.yaml")
    s1 = changed(v2, "risk", tight_stop_atr=v2["risk"]["stop_atr"])
    s2 = changed(s1, "risk", max_positions=10, max_weight=0.10)
    s3 = changed(s2, "factors", trend={**v2["factors"]["trend"], "steady": True})
    s4 = changed(s3, "factors", active=[name for name in v2["factors"]["active"] if name != "strength"])
    return {"V2": v2, "S1": s1, "S2": s2, "S3": s3, "S4": s4}


def summary(table):
    """The middle, worst and best of the five weekdays, for every candidate and period."""
    rows = {}
    for (name, period), group in table[table["left_out"].isna()].groupby(["name", "period"]):
        row = {label: float(getattr(group[column], how)()) for label, (column, how) in MEASURES.items()}
        row.update({"best weekday's return": float(group["total_return"].max()),
                    "swing between weekdays": float(group["total_return"].max() - group["total_return"].min()),
                    "worst drawdown": float(group["max_drawdown"].max()), "middle trades": float(group["trades"].median()),
                    "middle invested": float(group["average_invested"].median()),
                    "middle costs": float((group["fees"] + group["slippage"]).median())})
        without = table[(table["name"] == name) & (table["period"] == period) & table["left_out"].notna()]
        if len(without):
            row["leave one stock out, return"] = [float(without["total_return"].min()), float(without["total_return"].max())]
        rows.setdefault(name, {})[period] = row
    return rows


def choose(rows):
    pick = max((name for name in rows if name != "V2"), key=lambda name: rows[name]["development"]["middle Calmar"])
    checks = [{"period": period, "measure": label, "V2": rows["V2"][period][label], "pick": rows[pick][period][label],
               "better": rows[pick][period][label] > rows["V2"][period][label]} for period in PERIODS for label in MEASURES]
    return {"pick": pick, "checks": checks, "accepted": all(check["better"] for check in checks)}


def compare():
    table = sweep(candidates(), PERIODS)
    rows = summary(table)
    decision = choose(rows)
    FOLDER.mkdir(parents=True, exist_ok=True)
    table.to_csv(FOLDER / "sweep.csv", index=False, lineterminator="\n")
    save_json({"summary": rows, "decision": decision}, FOLDER / "comparison.json")
    return rows, decision
