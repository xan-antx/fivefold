"""Downloads raw data from the internet and saves it as CSV files with a manifest."""
import hashlib
import io
import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pandas as pd
import requests
import yfinance as yf

from .config import CACHE, FRESH, OLD, OLD_PERIOD, RAW, WEEK_ENDS

USER_AGENT = "fivefold-student-project/1.0 (python-requests)"
MTO_URL = "https://nsearchives.nseindia.com/archives/equities/mto/MTO_{:%d%m%Y}.DAT"
BHAV_URL = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{:%d%m%Y}.csv"
VIEWS_URL = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
             "en.wikipedia/all-access/user/{}/daily/{:%Y%m%d}/{:%Y%m%d}")
WORKERS = 4  # few enough to be polite to the servers
OLD_SYMBOLS = {"INFOSYSTCH": "INFY"}  # Infosys traded under this name until mid-2011
FRESH_DELIVERY_START = "2023-01-01"  # the fresh test starts in 2024 and the factor needs 60 sessions


def save_csv(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator="\n")


def download_prices(ticker, start, end):
    """Daily prices adjusted for splits and dividends. `end` is included."""
    day_after = (pd.Timestamp(end) + timedelta(days=1)).strftime("%Y-%m-%d")
    frame = yf.Ticker(ticker).history(start=start, end=day_after, auto_adjust=True)
    if frame.empty:
        raise RuntimeError(f"No price data came back for {ticker}")
    frame.index = frame.index.tz_localize(None).normalize()
    frame.index.name = "date"
    frame.columns = [c.lower().replace(" ", "_") for c in frame.columns]
    keep = ["open", "high", "low", "close", "volume", "dividends", "stock_splits"]
    return frame[keep].reset_index()


def parse_mto(text, day, symbols):
    """Rows of an NSE delivery file: 20, serial, symbol, series, traded, delivered, percent."""
    # On some holidays NSE answers with the file of the day before, so check the date inside.
    if f"10,MTO,{day:%d%m%Y}," not in text:
        return None
    rows = []
    for line in text.splitlines():
        parts = line.split(",")
        symbol = OLD_SYMBOLS.get(parts[2], parts[2]) if len(parts) == 7 else None
        if symbol in symbols and parts[0] == "20" and parts[3] == "EQ":
            rows.append((symbol, int(parts[4]), int(parts[5]), float(parts[6])))
    return rows


def download_delivery_day(day, symbols, cache="mto"):
    """One day's delivery rows, or None if NSE has no file. Finished days are cached."""
    path = CACHE / cache / f"{day:%Y%m%d}.csv"
    if path.exists():
        return pd.read_csv(path, parse_dates=["date"])
    for attempt in range(3):
        try:
            reply = requests.get(MTO_URL.format(day), headers={"User-Agent": USER_AGENT}, timeout=30)
            break
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    if reply.status_code == 404:
        return None
    reply.raise_for_status()  # a refusal stops the download; we do not work around it
    rows = parse_mto(reply.text, day, symbols)
    if rows is None:
        return None
    frame = pd.DataFrame(rows, columns=["symbol", "traded", "delivered", "percent"])
    frame.insert(0, "date", day)
    save_csv(frame, path)
    return frame


def download_delivery(days, symbols, saved=None, cache="mto"):
    """`saved` holds rows we already have, so only newer days are downloaded."""
    if saved is not None:
        days = days[days > saved["date"].max()]
    with ThreadPoolExecutor(WORKERS) as pool:
        frames = list(pool.map(lambda day: download_delivery_day(day, symbols, cache), days))
    missing = [str(day.date()) for day, frame in zip(days, frames) if frame is None]
    found = [frame for frame in frames if frame is not None and len(frame)]
    return pd.concat([saved] + found if saved is not None else found).sort_values(["date", "symbol"]), missing


def download_views(page, start, end):
    url = VIEWS_URL.format(page, pd.Timestamp(start), pd.Timestamp(end))
    reply = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    reply.raise_for_status()
    items = reply.json()["items"]
    dates = pd.to_datetime([item["timestamp"][:8] for item in items])
    return pd.DataFrame({"date": dates, "page": page, "views": [item["views"] for item in items]})


def find_corrections(prices):
    """Yahoo shows a flat bar with zero volume when it has no data. Ask NSE what really happened."""
    rows = []
    empty_days = sorted({day for frame in prices.values() for day in frame.index[frame["volume"] == 0]})
    for day in empty_days:
        reply = requests.get(BHAV_URL.format(day), headers={"User-Agent": USER_AGENT}, timeout=30)
        nse = None
        if reply.status_code != 404:
            reply.raise_for_status()
            nse = pd.read_csv(io.StringIO(reply.text), skipinitialspace=True)
            nse = nse[(nse["SERIES"] == "EQ") & (nse["DATE1"] == f"{day:%d-%b-%Y}")].set_index("SYMBOL")
        nobody_traded = all(frame["volume"].get(day, 0) == 0 for frame in prices.values())
        for stock, frame in prices.items():
            if nse is None and not nobody_traded:
                # NSE has no such file for older years. Others traded, so the market was open: change nothing.
                if frame["volume"].get(day, 1) == 0:
                    rows.append({"date": day, "stock": stock, "action": "keep",
                                 "why": "Yahoo had an empty bar; NSE has no file to repair it, so it was left as it is"})
            elif nse is None or nse.empty:
                rows.append({"date": day, "stock": stock, "action": "drop", "why": "NSE was closed that day"})
            elif frame.at[day, "volume"] == 0:
                bar, before = nse.loc[stock], frame.loc[:day].iloc[-2]
                # Bring NSE's plain price to the same split and dividend basis as Yahoo's.
                scale = before["close"] / bar["PREV_CLOSE"]
                later_splits = frame.loc[day:, "stock_splits"].replace(0, 1).prod()
                rows.append({"date": day, "stock": stock, "action": "replace",
                             "open": bar["OPEN_PRICE"] * scale, "high": bar["HIGH_PRICE"] * scale,
                             "low": bar["LOW_PRICE"] * scale, "close": bar["CLOSE_PRICE"] * scale,
                             "volume": round(bar["TTL_TRD_QNTY"] * later_splits),
                             "why": f"Yahoo had an empty bar; NSE price x {scale:.6f}"})
    return pd.DataFrame(rows, columns=["date", "stock", "action", "open", "high", "low", "close", "volume", "why"])


def pull(config, folder, end=None, saved_delivery=None):
    """Download everything into `folder` and write manifest.json next to it."""
    settings = config["data"]
    start, end = settings["start"], end or settings["end"]
    manifest = {"start": start, "end": end, "files": {}}

    def record(name, frame, source):
        save_csv(frame, folder / name)
        manifest["files"][name] = {
            "source": source,
            "downloaded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "rows": len(frame),
            "sha256": hashlib.sha256((folder / name).read_bytes()).hexdigest(),
        }

    days, prices = pd.DatetimeIndex([]), {}
    for symbol in config["universe"]:
        frame = download_prices(f"{symbol}.NS", start, end)
        prices[symbol] = frame.set_index("date")
        days = days.union(prices[symbol].index)
        record(f"{symbol}.csv", frame, f"Yahoo Finance {symbol}.NS, adjusted")
    for name, ticker in settings["indexes"].items():
        record(f"{name}.csv", download_prices(ticker, start, end), f"Yahoo Finance {ticker}")

    corrections = find_corrections(prices)
    record("corrections.csv", corrections, "Our repairs, checked against NSE sec_bhavdata_full files")
    days = days.difference(pd.DatetimeIndex(corrections.loc[corrections["action"] == "drop", "date"]))

    views_start = max(pd.Timestamp(start), pd.Timestamp(settings["views_start"]))
    views = [download_views(page, views_start, end) for page in settings["wikipedia_pages"]]
    record("views.csv", pd.concat(views), "Wikimedia pageviews API, en.wikipedia, user traffic")
    print("Prices and page views saved. Now the NSE delivery files.")

    delivery, missing = download_delivery(days, set(config["universe"]), saved_delivery)
    record("delivery.csv", delivery, "NSE archives, MTO_DDMMYYYY.DAT")
    manifest["delivery_days_missing"] = missing
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Saved {len(manifest['files'])} files in {folder}. Delivery days missing: {len(missing)}")


def pull_fresh(config):
    """Data for the 10 stocks of the fresh V2 test. Market files are copied, so both tests use the same ones."""
    settings, manifest = config["data"], {"files": {}}

    def note(name, rows, source):
        manifest["files"][name] = {"source": source, "rows": rows,
                                   "downloaded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                                   "sha256": hashlib.sha256((FRESH / name).read_bytes()).hexdigest()}

    FRESH.mkdir(parents=True, exist_ok=True)
    for name in ("nifty.csv", "vix.csv", "sp500.csv", "views.csv"):
        shutil.copyfile(RAW / name, FRESH / name)
        note(name, len(pd.read_csv(FRESH / name)), "Copied from data/raw")
    prices, stocks = {}, config["fresh_universe"]
    for stock in stocks:
        frame = download_prices(f"{stock}.NS", settings["start"], settings["end"])
        save_csv(frame, FRESH / f"{stock}.csv")
        note(f"{stock}.csv", len(frame), f"Yahoo Finance {stock}.NS, adjusted")
        prices[stock] = frame.set_index("date")
    corrections = find_corrections(prices)
    save_csv(corrections, FRESH / "corrections.csv")
    note("corrections.csv", len(corrections), "Our repairs, checked against NSE sec_bhavdata_full files")

    days = pd.DatetimeIndex(sorted(set().union(*(frame.index for frame in prices.values()))))
    days = days.difference(pd.DatetimeIndex(corrections.loc[corrections["action"] == "drop", "date"]))
    days = days[days >= FRESH_DELIVERY_START]
    delivery, missing = download_delivery(days, set(stocks), cache="mto_fresh")
    save_csv(delivery, FRESH / "delivery.csv")
    note("delivery.csv", len(delivery), "NSE archives, MTO_DDMMYYYY.DAT")
    manifest["delivery_days_missing"] = missing
    (FRESH / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8", newline="\n")
    print(f"Saved {len(manifest['files'])} files in {FRESH}. Delivery days missing: {len(missing)}")


def pull_old(config):
    """2008-2015 for the original ten stocks. 2008 and 2009 only warm up the averages."""
    start, end, stocks = "2008-01-01", OLD_PERIOD[1], config["universe"]
    manifest = {"start": start, "end": end, "files": {}}

    def record(name, frame, source):
        save_csv(frame, OLD / name)
        manifest["files"][name] = {"source": source, "rows": len(frame),
                                   "downloaded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                                   "sha256": hashlib.sha256((OLD / name).read_bytes()).hexdigest()}

    prices = {}
    for stock in stocks:
        frame = download_prices(f"{stock}.NS", start, end)
        prices[stock] = frame.set_index("date")
        record(f"{stock}.csv", frame, f"Yahoo Finance {stock}.NS, adjusted")
    for name, ticker in config["data"]["indexes"].items():
        record(f"{name}.csv", download_prices(ticker, start, end), f"Yahoo Finance {ticker}")
    corrections = find_corrections(prices)
    record("corrections.csv", corrections, "Our repairs")
    views = pd.read_csv(RAW / "views.csv")
    record("views.csv", views[views["date"] <= end], "Copied from data/raw. It starts in July 2015")

    days = pd.DatetimeIndex(sorted(set().union(*(frame.index for frame in prices.values()))))
    days = days.difference(pd.DatetimeIndex(corrections.loc[corrections["action"] == "drop", "date"]))
    # The weekly rule needs the last session of each week. Add the weeks before the list begins.
    listed = pd.read_csv(WEEK_ENDS, parse_dates=["date"])["date"]
    ends = pd.Series(days).groupby(days.to_period("W-SUN")).max()
    earlier = ends[ends.dt.to_period("W-SUN") < listed.min().to_period("W-SUN")]
    save_csv(pd.concat([earlier, listed]).to_frame("date"), WEEK_ENDS)

    delivery, missing = download_delivery(days[days >= "2009-07-01"], set(stocks), cache="mto_old")
    record("delivery.csv", delivery, "NSE archives, MTO_DDMMYYYY.DAT")
    manifest["delivery_days_missing"] = missing
    (OLD / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8", newline="\n")
    print(f"Saved {len(manifest['files'])} files in {OLD}. Delivery days missing: {len(missing)} {missing[:10]}")
