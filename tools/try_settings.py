"""The three alternative settings, written down before any of them was run. Development data only.

Reason: with the starting rules, costs took about 95% of the profit before costs, and 9 of 10 exits
were stops after a median of 6 sessions. The factors look at months, but the stop reacts to days.
Choice rule, fixed in advance: take the highest Calmar ratio on 2016-2021. Keep the starting
rules if no alternative beats them. Then look at validation once, and keep the choice whatever it shows.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fivefold.config import RESULTS, changed, load_config  # noqa: E402
from fivefold.pipeline import run_period, save_json  # noqa: E402

START = changed(load_config(), "risk", stop_atr=2.0, cooldown_sessions=5)
CASES = {
    "starting rules": START,
    "1: stop 3 x ATR instead of 2": changed(START, "risk", stop_atr=3.0),
    "2: stop 4 x ATR instead of 2": changed(START, "risk", stop_atr=4.0),
    "3: wait 20 sessions after a stop-out instead of 5": changed(START, "risk", cooldown_sessions=20),
}
KEYS = ["total_return", "yearly_return", "max_drawdown", "calmar", "trades", "win_rate", "fees", "slippage", "pauses"]

if __name__ == "__main__":
    rows = []
    for name, config in CASES.items():
        m = run_period(config, *config["periods"]["development"]).metrics["strategy"]
        rows.append({"case": name, **{key: m[key] for key in KEYS}})
        print(rows[-1])
    save_json(rows, RESULTS / "experiments.json")
