"""Fresh cards for the next open. Uses data/live only; the saved history in data/raw is never changed."""
from datetime import datetime, timedelta, timezone

import pandas as pd

from .config import LIVE, RAW
from .data import load_dataset
from .download import pull
from .explain import card_text, make_card
from .pipeline import run_period
from .telegram import offer_to_send

INDIA = timezone(timedelta(hours=5, minutes=30))
EVENING = 19  # by 7 PM the day's prices and NSE delivery file are complete


def last_complete_day(now):
    """Today only counts once the evening files are out. Half a day of trading would mislead us."""
    return now.date() if now.hour >= EVENING else now.date() - timedelta(days=1)


def latest_cards(config):
    end = str(last_complete_day(datetime.now(INDIA)))
    saved = pd.read_csv(RAW / "delivery.csv", parse_dates=["date"])
    pull(config, LIVE, end=end, saved_delivery=saved)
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
