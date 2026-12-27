"""Rebuilds the 2010-2015 result without the engine, and shows where the money was lost. It changes no rule."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

from diagnose_v1 import summary  # noqa: E402
from facts_v2 import study_facts  # noqa: E402
from fivefold import proofs  # noqa: E402
from fivefold.config import RESULTS  # noqa: E402
from fivefold.pipeline import save_json  # noqa: E402

if __name__ == "__main__":
    study = ("v3", "old", "old")
    config, data, signals, result = proofs.baseline(*study)
    facts, equity = study_facts(*study), result.equity
    # V3 has one stop distance, so the tight and normal stop labels of V1 and V2 do not apply here.
    del facts["share_of_days_in_tight_mode"]
    trades = result.trades.assign(costs=result.trades["entry_fees"] + result.trades["exit_fees"] + result.trades["slippage"])
    facts["exits"] = {name: summary(group) for name, group in trades.groupby("exit_reason")}
    paused, on = pd.Series(False, equity.index), False
    for day in equity.index:
        names = set(result.events.loc[result.events["date"] == day, "event"])
        on = True if "paused" in names else False if "resumed" in names else on
        paused[day] = on
    market = data.close.loc[equity.index].pct_change().mean(axis=1)  # the ten stocks, equal parts
    facts["events"] = result.events[result.events["event"].isin(["paused", "resumed"])].astype(str).to_dict("records")
    facts["share_of_days_paused"] = float(paused.mean())
    facts["ten_stocks_return_while_paused"] = float((1 + market[paused.shift(1, fill_value=False)]).prod() - 1)
    facts["profit_by_vote_total_at_entry"] = {
        str(int(v)): {"trades": len(g), "profit": float(g["profit"].sum()), "win_rate": float((g["profit"] > 0).mean())}
        for v, g in result.trades.groupby([signals.own.at[t.signal_date, t.stock] for t in result.trades.itertuples()])}
    save_json(facts, RESULTS / "v3" / "old" / "why.json")
