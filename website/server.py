"""The Fivefold website. Only Python's own web server is used, so there is nothing extra to install.

The orders come from src/fivefold/orders.py, the same file that writes the Telegram message.
"""
import json
import threading
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from fivefold import indicators as ind
from fivefold.config import ROOT, load_config
from fivefold.data import load_dataset
from fivefold.details import agents, reasons, stock_record, whole_test
from fivefold.orders import NAMES, SETTINGS, XRAY, daily_message, data_folder, todays_orders
from fivefold.pipeline import load_json
from fivefold.v4 import FROZEN_V4

STATIC = Path(__file__).parent / "static"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}
CANDLES = 250


class BadRequest(Exception):
    """The page asked for something that does not exist."""


@lru_cache(maxsize=2)
def prices(until):
    config = load_config(FROZEN_V4)
    return load_dataset(until, data_folder(until), config)


def person(query):
    """The money and the shares that the page sends, for example hold=SBIN:8:1092.5,TCS:3:2400"""
    try:
        money = float(query.get("money") or SETTINGS["money"])
        holdings = {}
        for item in filter(None, query.get("hold", "").split(",")):
            stock, shares, paid = item.split(":")
            if stock not in NAMES:
                raise ValueError
            holdings[stock] = (int(shares), float(paid))
    except ValueError as error:
        raise BadRequest("Please check the amount and the shares.") from error
    if not 1_000 <= money <= 1_000_000_000 or any(n < 1 or n > 10_000_000 or not 0 < paid < 10_000_000 for n, paid in holdings.values()):
        raise BadRequest("Please enter an amount from ₹1,000, and shares and prices above zero.")
    return money, holdings


def today(query):
    """Everything on the first screen: the market, the ten prices, and this person's orders."""
    day = todays_orders(*person(query))
    data = prices(day["until"])
    for order in day["orders"]:
        close = data.close[order["stock"]]
        order["day_change"] = round(float(close.iloc[-1] / close.iloc[-2] - 1), 4)
        order["line"] = close.iloc[-30:].round(2).tolist()
    nifty = data.nifty["close"].dropna()
    day["market"] = {"nifty": round(float(nifty.iloc[-1]), 2), "nifty_change": round(float(nifty.iloc[-1] / nifty.iloc[-2] - 1), 4)}
    return day


def stock(query):
    """Candles and news for one stock."""
    code = query.get("symbol")
    if code not in NAMES:
        raise BadRequest("This is not one of the ten stocks.")
    until = load_json(XRAY / "index.json")["uses_data_until"]
    data, page = prices(until), load_json(XRAY / f"{code}.json")
    table = {name: getattr(data, name)[code] for name in ("open", "high", "low", "close", "volume")}
    averages = {days: ind.ema(table["close"], days) for days in (20, 50, 200)}
    company = page["5_company_today"] or {}
    return {"stock": code, "name": NAMES[code], "days": [str(d.date()) for d in data.days[-CANDLES:]],
            **{name: column.iloc[-CANDLES:].round(2).tolist() for name, column in table.items()},
            **{f"ema{days}": averages[days].iloc[-CANDLES:].round(2).tolist() for days in (20, 50)},
            **reasons(code, *(float(average.iloc[-1]) for average in averages.values())), "returns": page["4_why_it_moved"]["returns"],
            "year_low": round(float(table["low"].iloc[-252:].min()), 2), "year_high": round(float(table["high"].iloc[-252:].max()), 2),
            "numbers": company.get("numbers", {}), "numbers_from": (company.get("fetched_at") or "")[:10], "news": company.get("news", [])[:5]}


def developer(query):
    """How the order was made, and how the rules did in the past."""
    code = query.get("symbol")
    if code not in NAMES:
        raise BadRequest("This is not one of the ten stocks.")
    money, holdings = person(query)
    order = next(order for order in todays_orders(money, holdings)["orders"] if order["stock"] == code)
    return {"agents": agents(code, order, money), "stock": stock_record(code), "all": whole_test()}


def past(_):
    """The short record on the "How it works" page. Holding the ten stocks is always shown next to it."""
    rows = []
    for period in ("2010-2015", "2016-2023", "2024-2026"):
        metrics = load_json(ROOT / "results" / "v4" / period / "metrics.json")["comparisons"]
        rows.append({"period": period, **{name: {key: metrics[name]["without_interest"][key] for key in ("total_return", "max_drawdown")}
                                          for name in ("strategy", "buy_and_hold", "nifty")}})
    return {"periods": rows, "value": load_json(ROOT / "reports" / "v4_summary.json")["value_of_10_lakh_from_2010_to_2026"]}


ROUTES = {"/api/today": today, "/api/stock": stock, "/api/developer": developer, "/api/past": past, "/api/message": lambda query: {"text": daily_message(*person(query))}}


def answer(address):
    """Turns an address into (status, content type, bytes)."""
    parts = urlparse(address)
    if parts.path in ROUTES:
        pack = lambda value: json.dumps(value, ensure_ascii=False, allow_nan=False, default=plain).encode("utf-8")
        try:
            status, body = 200, pack(ROUTES[parts.path]({key: values[0] for key, values in parse_qs(parts.query).items()}))
        except BadRequest as error:
            status, body = 400, pack({"error": str(error)})
        except Exception as error:  # the visitor gets a clear sentence, and the terminal shows what happened
            print(f"Problem with {parts.path}: {type(error).__name__}: {error}")
            status, body = 500, pack({"error": "Something went wrong here. Please try again."})
        return status, "application/json; charset=utf-8", body
    name = "index.html" if parts.path == "/" else parts.path.lstrip("/")
    path = (STATIC / name).resolve()
    if path.parent != STATIC.resolve() or not path.is_file():  # only files directly inside static/
        return 404, "text/plain; charset=utf-8", b"Not found"
    return 200, TYPES.get(path.suffix, "application/octet-stream"), path.read_bytes()


def plain(value):
    """numpy numbers as ordinary numbers"""
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, kind, body = answer(self.path)
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def run(refresh):
    """Opens the site at once with the saved prices, and fetches newer ones in the background."""
    def newer_prices():
        try:
            refresh()
            print("Prices are up to date. Reload the page to see them.")
        except Exception as error:
            print(f"Newer prices could not be downloaded ({type(error).__name__}). The saved ones are shown.")
    threading.Thread(target=newer_prices, daemon=True).start()
    port = SETTINGS["port"]
    print(f"Fivefold is open at http://localhost:{port}  (press Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()  # only this computer can open it
