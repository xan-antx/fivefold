"""Fresh cards for the next open. Uses data/live only; the saved history in data/raw is never changed."""
from datetime import datetime, timedelta, timezone

import pandas as pd

from .config import LIVE, RAW, ROOT, load_config
from .data import load_dataset
from .download import pull
from .decision import build_signals
from .engine import buy_and_hold, nifty_growth, run_backtest
from .explain import card_text, make_card
from .pipeline import load_json, run_period, save_json
from .telegram import offer_to_send

INDIA = timezone(timedelta(hours=5, minutes=30))
EVENING = 19  # by 7 PM the day's prices and NSE delivery file are complete


def last_complete_day(now):
    """Today only counts once the evening files are out. Half a day of trading would mislead us."""
    return now.date() if now.hour >= EVENING else now.date() - timedelta(days=1)


def fresh_data(config):
    """Downloads everything up to the last complete day into data/live. Returns that day."""
    end = str(last_complete_day(datetime.now(INDIA)))
    saved = pd.read_csv(RAW / "delivery.csv", parse_dates=["date"])
    pull(config, LIVE, end=end, saved_delivery=saved)
    return end


def latest_cards(config):
    end = fresh_data(config)
    run = run_period(config, config["periods"]["unseen"][0], end, load_dataset(end, LIVE))
    day = run.data.days[-1]
    return day, [make_card(run.data, run.signals, run.result, config, day, stock) for stock in config["universe"]]


def print_today(config):
    day, cards = latest_cards(config)
    order = ["BUY", "SELL", "HOLD", "STAY OUT"]
    cards.sort(key=lambda card: order.index(card["action"]))
    text = f"Fivefold after the close of {day:%d %b %Y}, for the next open\n\n" + "\n\n".join(map(card_text, cards))
    print("\n" + text)
    offer_to_send(text)


# The forward test ------------------------------------------------------------------------------
FORWARD = ROOT / "forward"
FORWARD_START = "2026-12-28"  # the first open after the V3 freeze


def forward(hashes):
    """Writes today's predictions to a dated file, before the market opens, and scores the test so far.

    V3 and V2 both start with 10 lakh and no stocks on the first day. A written prediction is never changed.
    """
    configs = {name: load_config(ROOT / f"config_{name.lower()}_frozen.yaml") for name in ("V3", "V2")}
    end = fresh_data(configs["V3"])
    data = load_dataset(end, LIVE)
    day, results, cards = data.days[-1], {}, {}
    for name, config in configs.items():
        signals = build_signals(data, config)
        results[name] = run_backtest(data, signals, config, FORWARD_START, end)
        cards[name] = [make_card(data, signals, results[name], config, day, stock) for stock in config["universe"]]
    path = FORWARD / f"after_{day:%Y-%m-%d}.json"
    if path.exists():
        print(f"{path.name} was already written on {load_json(path)['written_at']}. It is not changed.")
    else:
        save_json({"written_at": datetime.now(INDIA).isoformat(timespec="seconds"), "uses_data_until": str(day.date()),
                   "config_sha256": hashes, "cards": cards}, path)
        print(f"Wrote forward/{path.name}")
    for card in cards["V3"]:
        print(f"  {card['stock']:11} {card['action']:9}" + (f" about {card['entry']:,.2f}, stop {card['stop']:,.2f}, "
              f"{card['shares']} shares" if card["action"] == "BUY" else ""))
    if results["V3"].equity.empty:
        print(f"The forward test starts at the open of {FORWARD_START}. There is no result yet.")
        return
    config = configs["V3"]
    score = {name: float(result.equity["equity"].iloc[-1]) for name, result in results.items()}
    score["Same stocks, held"] = float(buy_and_hold(data, config, FORWARD_START, end).iloc[-1])
    score["Nifty 50"] = float(nifty_growth(data, config, FORWARD_START, end).iloc[-1])
    save_json({"from": FORWARD_START, "until": str(day.date()), "sessions": len(results["V3"].equity),
               "value_of_10_lakh": score}, FORWARD / "score.json")
    print(f"Forward test, {FORWARD_START} to {day.date()}:", {name: f"{value:,.0f}" for name, value in score.items()})


def xray_and_forward_v4(digest):
    """Fresh X-ray files, and a dated V4 prediction that is never changed later."""
    from .v4 import FROZEN_V4
    from .xray import OUT, broken_levels, build_all, score_forward
    config = load_config(FROZEN_V4)
    end = fresh_data(config)
    index = build_all(LIVE, end)
    save_json(broken_levels(), OUT / "moments.json")
    for row in index["stocks"]:
        print(f"  {row['action']:7} {row['in_one_line']}")
    data = load_dataset(end, LIVE, config)
    result, score = score_forward(data, config, FORWARD_START, end)
    path = FORWARD / "v4" / f"after_{data.days[-1]:%Y-%m-%d}.json"
    if path.exists():
        print(f"{path.name} was already written on {load_json(path)['written_at']}. It is not changed.")
    else:
        last = result.decisions[result.decisions["date"] == result.decisions["date"].max()]
        save_json({"written_at": datetime.now(INDIA).isoformat(timespec="seconds"), "uses_data_until": str(data.days[-1].date()),
                   "config_sha256": digest, "forward_start": FORWARD_START,
                   "places": last.drop(columns=["date", "level"]).round(6).to_dict("records")}, path)
        print(f"Wrote forward/v4/{path.name}")
    if score:
        save_json({"from": FORWARD_START, "until": str(data.days[-1].date()), "value_of_10_lakh": score}, FORWARD / "v4" / "score.json")
        print("V4 forward test:", {name: f"{value:,.0f}" for name, value in score.items()})
    else:
        print(f"The V4 forward test starts at the open of {FORWARD_START}. There is no result yet.")
