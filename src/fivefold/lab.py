"""The Factor Lab in Developer mode: the final rules with some of them switched off or moved, on 2016 to 2023 only.

It changes no order, saves nothing, and never loads a price after 2023.
"""
import copy
from functools import lru_cache
from threading import Lock

from .final import FROZEN, VOTES, build_signals, prepared
from .config import load_config
from .v4 import compare, run_v4

STUDY = "2016-2023"
ONE_AT_A_TIME = Lock()  # visitors who ask for the same test at once then share one calculation
# Switching a safety rule off means a limit that can never be reached, exactly as in the saved factor test.
SAFETY = {"stop": {"places": {"level_atr": 1000.0}, "safety": {"loss_per_trade": 9.0}}, "overall": {"safety": {"overall_fall": 9.0}}}
SWITCHES = [(name, f"{name.title()} agent") for name in VOTES] + [("stop", "Stop loss"), ("overall", "Overall limit")]
SLIDERS = {"start": ("Every stock starts with", "% of the capital", 5, 10, 0.5), "distance": ("Stop loss distance", " normal days", 2, 8, 0.5)}


def controls():
    """What can be changed, with the values of the final rules."""
    places = load_config(FROZEN)["places"]
    real = {"start": places["normal"] * 100, "distance": places["level_atr"]}
    return {"switches": [{"id": key, "name": name} for key, name in SWITCHES],
            "sliders": [{"id": key, "name": name, "unit": unit, "low": low, "high": high, "step": step, "real": round(real[key], 2)}
                        for key, (name, unit, low, high, step) in SLIDERS.items()]}


def read(query):
    """Turns the address into settings. Anything outside the switches and sliders is refused."""
    off = sorted(set(filter(None, query.get("off", "").split(","))))
    if not set(off) <= {key for key, _ in SWITCHES}:
        raise ValueError("That rule does not exist.")
    values = []
    for slider in controls()["sliders"]:
        value = float(query.get(slider["id"], slider["real"]))
        if not slider["low"] <= value <= slider["high"]:
            raise ValueError(f"{slider['name']} must be from {slider['low']} to {slider['high']}.")
        values.append(round(value, 2))
    return tuple(off), *values


@lru_cache(maxsize=64)
def replay(off, start_share, distance):
    """One full run. Returns the main numbers, the same for just keeping the stocks, and the daily account."""
    frozen, data, _, start, end = prepared(STUDY)
    config = copy.deepcopy(frozen)
    config["places"].update(normal=start_share / 100, level_atr=distance)
    config["votes"] = [name for name in VOTES if name not in off]
    for key in SAFETY:
        if key in off:
            for section, changes in SAFETY[key].items():
                config[section].update(changes)
    result = run_v4(data, build_signals(data, config), config, start, end)
    table, curves, invested = compare(data, result, config, start, end)
    ours, held = table["strategy"]["without_interest"], table["buy_and_hold"]["without_interest"]
    numbers = {"return": ours["total_return"], "fall": ours["max_drawdown"], "orders": len(result.fills), "invested": invested}
    keeping = {"return": held["total_return"], "fall": held["max_drawdown"]}
    return numbers, keeping, curves["strategy"]


def experiment(query):
    """The changed rules next to the real ones."""
    settings, real = read(query), ((), *(slider["real"] for slider in controls()["sliders"]))
    with ONE_AT_A_TIME:
        (now, keeping, now_line), (new, _, new_line) = replay(*real), replay(*settings)
    weeks = now_line[::-1].iloc[::5][::-1].index  # one point for every five market days, counted back from the last
    return {"changed": settings != real, "real": now, "tried": new, "keeping": keeping, "dates": [str(day.date()) for day in weeks],
            "value": {"real": now_line.loc[weeks].round(0).tolist(), "tried": new_line.loc[weeks].round(0).tolist()}}
