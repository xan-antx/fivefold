"""Loads the saved CSV files, and never returns a row after the date you ask for."""
import hashlib
import json
from dataclasses import dataclass

import pandas as pd

from .config import RAW, load_config


@dataclass
class Dataset:
    """Tables with one row per trading day and one column per stock."""
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    close: pd.DataFrame
    volume: pd.DataFrame
    delivery: pd.DataFrame   # percent of traded shares taken into demat accounts
    nifty: pd.DataFrame      # open, high, low, close of the Nifty 50
    vix: pd.Series           # India VIX close
    views: pd.Series         # total Wikipedia views per calendar day, all pages together

    @property
    def days(self):
        return self.close.index


def read_until(path, end_date):
    frame = pd.read_csv(path, parse_dates=["date"])
    return frame[frame["date"] <= pd.Timestamp(end_date)]


def load_prices(end_date, folder, stocks):
    """Price tables by stock, with the few proven Yahoo errors repaired from corrections.csv."""
    prices = {stock: read_until(folder / f"{stock}.csv", end_date).set_index("date") for stock in stocks}
    for fix in read_until(folder / "corrections.csv", end_date).itertuples():
        if fix.action == "drop":
            prices[fix.stock] = prices[fix.stock].drop(fix.date, errors="ignore")
        elif fix.action == "replace":
            bar = [fix.open, fix.high, fix.low, fix.close, int(fix.volume)]
            prices[fix.stock].loc[fix.date, ["open", "high", "low", "close", "volume"]] = bar
    return prices


def load_dataset(end_date, folder=RAW, config=None):
    """All data up to and including end_date. Later rows are dropped as each file is read."""
    config = config or load_config()
    stocks = load_prices(end_date, folder, config["universe"])

    def table(column):
        return pd.DataFrame({stock: frame[column] for stock, frame in stocks.items()}).sort_index()

    close = table("close")
    delivery = read_until(folder / "delivery.csv", end_date)
    delivery = delivery.pivot(index="date", columns="symbol", values="percent")
    nifty = read_until(folder / "nifty.csv", end_date).set_index("date")
    vix = read_until(folder / "vix.csv", end_date).set_index("date")["close"]
    views = read_until(folder / "views.csv", end_date).pivot(index="date", columns="page", values="views")
    return Dataset(
        open=table("open"), high=table("high"), low=table("low"), close=close, volume=table("volume"),
        delivery=delivery.reindex(index=close.index, columns=close.columns),
        nifty=nifty[["open", "high", "low", "close"]].reindex(close.index),
        vix=vix,
        # min_count: a day counts only if every page has a number
        views=views.sum(axis=1, min_count=len(config["data"]["wikipedia_pages"])),
    )


def check_data(folder=RAW, config=None):
    """Quality checks on the raw files. Returns rows of (check, status, detail)."""
    config = config or load_config()
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    rows = []

    def add(check, problems, detail=""):
        problems = list(problems)
        status = "pass" if not problems else "look"
        text = detail if not problems else f"{len(problems)} found: " + "; ".join(map(str, problems[:15]))
        rows.append({"check": check, "status": status, "detail": text})

    changed = [name for name, info in manifest["files"].items()
               if hashlib.sha256((folder / name).read_bytes()).hexdigest() != info["sha256"]]
    add("File fingerprints match the manifest", changed, f"{len(manifest['files'])} files")
    add("NSE delivery file exists for every day", manifest["delivery_days_missing"])

    corrections = pd.read_csv(folder / "corrections.csv", parse_dates=["date"])
    add("Repairs to Yahoo prices (corrections.csv)",
        [f"{day.date()} {action} {len(group)} stocks" for (day, action), group in corrections.groupby(["date", "action"])])
    frames = load_prices("2100-01-01", folder, config["universe"])
    for name in config["data"]["indexes"]:
        frames[name] = pd.read_csv(folder / f"{name}.csv", parse_dates=["date"]).set_index("date")
    all_days = pd.DatetimeIndex(sorted(set().union(*(frames[s].index for s in config["universe"]))))
    delivery = pd.read_csv(folder / "delivery.csv", parse_dates=["date"])

    for name, frame in frames.items():
        add(f"{name}: dates in order, no repeats",
            [] if frame.index.is_monotonic_increasing and frame.index.is_unique else ["bad order"],
            f"{len(frame)} rows, {frame.index[0].date()} to {frame.index[-1].date()}")
        if name != "sp500":
            add(f"{name}: no missing trading days", [d.date() for d in all_days.difference(frame.index)])
        prices = frame[["open", "high", "low", "close"]]
        # a hair of tolerance, because adjusted prices carry rounding noise
        wrong = (prices.min(axis=1) <= 0) | (frame["high"] < prices.max(axis=1) * 0.9999) \
            | (frame["low"] > prices.min(axis=1) * 1.0001) | prices.isna().any(axis=1)
        add(f"{name}: high and low fit open and close", [d.date() for d in frame.index[wrong]])

    for stock in config["universe"]:
        frame = frames[stock]
        add(f"{stock}: volume above zero", [d.date() for d in frame.index[frame["volume"] <= 0]])
        jumps = frame["close"].pct_change()
        jumps = jumps[jumps.abs() > 0.15]
        add(f"{stock}: one-day moves above 15%", [f"{d.date()} {m:+.1%}" for d, m in jumps.items()])
        mine = delivery[delivery["symbol"] == stock]
        bad = mine[(mine["percent"] <= 0) | (mine["percent"] > 100)
                   | ((mine["delivered"] / mine["traded"] * 100 - mine["percent"]).abs() > 0.02)]
        add(f"{stock}: delivery percent between 0 and 100 and adds up", [d.date() for d in bad["date"]],
            f"median {mine['percent'].median():.1f}%")
        add(f"{stock}: delivery number for every day", [d.date() for d in frame.index[frame.index >= delivery["date"].min()].difference(mine["date"])])

    vix = frames["vix"]["close"]
    add("vix: between 5 and 100", [d.date() for d in vix.index[(vix < 5) | (vix > 100)]],
        f"lowest {vix.min():.1f}, highest {vix.max():.1f}")
    views = pd.read_csv(folder / "views.csv", parse_dates=["date"]).pivot(index="date", columns="page", values="views")
    every_day = pd.date_range(views.index[0], views.index[-1])
    add("Wikipedia: every page has a number every day",
        [d.date() for d in every_day.difference(views.dropna().index)], f"{len(views)} days")
    return rows
