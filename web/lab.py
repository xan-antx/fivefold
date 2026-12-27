"""Factor Lab: runs changed copies of the frozen rules on 2016-2023 only. Nothing is saved."""
from functools import lru_cache

from fivefold.config import RAW, changed
from fivefold.data import load_dataset
from fivefold.metrics import period_returns
from fivefold.pipeline import run_period
from fivefold.v4 import build_v4_signals, run_v4
from fivefold.v4 import compare as compare_v4

from .saved import points
from .settings import config_for, kind_of

NAMES = {"trend": "Trend", "strength": "Relative strength", "delivery": "Delivery", "fear": "Fear", "panic": "Crowd Panic"}


RULES = {"half": ("Sell half when the level breaks", {"level_atr": 1000.0}), "fear_rule": ("Own more when fear is high", {"fear_extra": 0.0}),
         "dip_rule": ("Own more on a dip in an uptrend", {"dip_extra": 0.0}), "delivery_rule": ("Follow delivery", {"delivery_extra": 0.0})}


def place_controls(config):
    """V4 has rules to switch off instead of factors. An unreachable level means the half sale never happens."""
    places = config["places"]
    return {"title": "Rules of V4", "period": config["periods"]["proofs"],
            "factors": [{"id": name, "name": label, "own": True, "note": ""} for name, (label, _) in RULES.items()],
            "sliders": [{"id": "normal", "name": "Normal place of each stock, %", "min": 5, "max": 10, "step": 0.5, "value": places["normal"] * 100},
                        {"id": "level", "name": "Level distance, in ATRs", "min": 2, "max": 8, "step": 0.5, "value": places["level_atr"]}]}


def controls(version):
    """The sliders for one version. Starting values come from its frozen config."""
    config = config_for(version)
    if kind_of(version) == "places":
        return place_controls(config)
    rules, stop = config["decision"], config["risk"]["stop_atr"]
    sliders = ([{"id": "buy", "name": "Own votes needed to buy", "min": 1, "max": 3, "step": 1, "value": rules["min_own_votes"]},
                {"id": "sell", "name": "Own votes that make us sell", "min": -3, "max": 0, "step": 1, "value": rules["sell_own_votes"]}]
               if rules.get("separate_jobs") else
               [{"id": "buy", "name": "Score needed to buy", "min": 0, "max": 1, "step": 0.1, "value": rules["buy_score"]},
                {"id": "sell", "name": "Score that makes us sell", "min": -1, "max": 0.2, "step": 0.1, "value": rules["sell_score"]}])
    sliders.append({"id": "stop", "name": "Stop distance, in ATRs", "min": 1, "max": 6, "step": 0.5, "value": stop})
    own = config["factors"]["stock_factors"]
    return {"title": "Factors that vote", "sliders": sliders, "period": config["periods"]["proofs"],
            "factors": [{"id": name, "name": NAMES[name], "own": name in own, "note": "about the stock" if name in own else "about the market"} for name in config["factors"]["active"]]}


def check_request(version, body):
    """Reads the visitor's settings and refuses anything outside the sliders."""
    setup = controls(version)
    names = [factor["id"] for factor in setup["factors"]]
    active = body.get("active", names)
    if not isinstance(active, list) or any(name not in names for name in active):
        raise ValueError("The list of factors is not valid.")
    if kind_of(version) == "votes" and not any(factor["own"] and factor["id"] in active for factor in setup["factors"]):
        raise ValueError("Keep at least one of Trend, Relative strength or Delivery. Without them no stock can be bought.")
    values = []
    for slider in setup["sliders"]:
        value = body.get(slider["id"], slider["value"])
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not slider["min"] <= value <= slider["max"]:
            raise ValueError(f"{slider['name']} must be between {slider['min']} and {slider['max']}.")
        values.append(round(float(value), 2))
    return tuple(name for name in names if name in active), tuple(values)


def experiment_places(version, active, values):
    """V4 with some of its rules switched off or moved."""
    config, (normal, level) = config_for(version), values
    places = {"normal": normal / 100, "level_atr": level}
    for name, (_, without) in RULES.items():
        places.update({} if name in active else without)
    config = changed(config, "places", **places)
    start, end = config["periods"]["proofs"]
    data = load_dataset(end, RAW, config)
    result = run_v4(data, build_v4_signals(data, config), config, start, end)
    table, curves, invested = compare_v4(data, result, config, start, end)
    metrics = {**table["strategy"]["without_interest"], "trades": len(result.fills), "average_invested": invested}
    return metrics, curves, period_returns(curves["strategy"], config["places"]["start_capital"], "YE")


@lru_cache(64)
def experiment(version, active, values):
    if kind_of(version) == "places":
        return experiment_places(version, active, values)
    buy, sell, stop = values
    config = config_for(version)
    rules = {"min_own_votes": buy, "sell_own_votes": sell} if config["decision"].get("separate_jobs") else {"buy_score": buy, "sell_score": sell}
    config = changed(changed(changed(config, "factors", active=list(active)), "decision", **rules), "risk", stop_atr=stop)
    start, end = config["periods"]["proofs"]
    run = run_period(config, start, end, load_dataset(end, RAW, config))
    return run.metrics["strategy"], run.curves, period_returns(run.curves["strategy"], config["risk"]["start_capital"], "YE")


def compare(version, body):
    active, values = check_request(version, body)
    setup = controls(version)
    normal_values = tuple(round(float(slider["value"]), 2) for slider in setup["sliders"])
    normal, curves, years = experiment(version, tuple(factor["id"] for factor in setup["factors"]), normal_values)
    test, test_curves, test_years = experiment(version, active, values)
    keys = [("total_return", "Total return", "percent"), ("max_drawdown", "Maximum drawdown", "fall"), ("calmar", "Calmar", "ratio"),
            ("trades", "Buys and sales" if kind_of(version) == "places" else "Trades", "count"), ("win_rate", "Win rate", "share"), ("average_invested", "Money invested, average", "share")]
    rows = [{"id": key, "name": name, "kind": kind, "before": normal.get(key), "after": test.get(key),
             "change": test[key] - normal[key] if test.get(key) is not None and normal.get(key) is not None else None} for key, name, kind in keys if key in normal]
    return {"rows": rows, "changed": (active, values) != (tuple(factor["id"] for factor in setup["factors"]), normal_values),
            "period": setup["period"], "held": curves["buy_and_hold"].iloc[-1] / config_for(version)["risk"]["start_capital"] - 1,
            "years": [{"year": day.year, "before": before, "after": after} for (day, before), after in zip(years.items(), test_years)],
            "series": [{"id": "strategy", "name": "Frozen rules", "growth": points(curves["strategy"])},
                       {"id": "experiment", "name": "Experiment", "growth": points(test_curves["strategy"])}]}
