"""The Fivefold website. Only Python's own web server is used, so there is nothing extra to install.

Every number sent to the page is read from a file in this project or calculated from the saved prices.
A historical review is made with data up to the chosen day only. The outcome is a separate request.
"""
import json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd

from fivefold.config import RAW, ROOT, changed, load_config
from fivefold.data import load_dataset
from fivefold.pipeline import load_json
from fivefold.metrics import period_returns
from fivefold.v4 import CASES, FROZEN_V4, build_v4_signals, compare, run_v4
from fivefold.xray import make_pages

STATIC = Path(__file__).parent / "static"
XRAY = ROOT / "reports" / "xray"
PORT = 8700
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".svg": "image/svg+xml"}
COMPANIES = {
    "RELIANCE": ("Reliance Industries", "Energy, retail and telecom"), "HDFCBANK": ("HDFC Bank", "Private sector bank"),
    "ICICIBANK": ("ICICI Bank", "Private sector bank"), "SBIN": ("State Bank of India", "Public sector bank"),
    "INFY": ("Infosys", "Information technology"), "TCS": ("Tata Consultancy Services", "Information technology"),
    "ITC": ("ITC", "Consumer goods"), "HINDUNILVR": ("Hindustan Unilever", "Consumer goods"),
    "LT": ("Larsen & Toubro", "Engineering and construction"), "BHARTIARTL": ("Bharti Airtel", "Telecom"),
}
FIRST_REVIEW, OUTCOME_SESSIONS = "2016-06-01", 60


class BadRequest(Exception):
    """The page asked for a company or a date that we do not have."""


def company(symbol):
    if symbol not in COMPANIES:
        raise BadRequest(f"{symbol} is not one of the ten companies covered.")
    name, sector = COMPANIES[symbol]
    return {"symbol": symbol, "name": name, "sector": sector}


def weekly(values, count=53):
    """The last closes, one per five sessions. The seal of each company is drawn from these."""
    return values[::-1][::5][:count][::-1]


@lru_cache(maxsize=1)
def dataset():
    config = load_config(FROZEN_V4)
    data = load_dataset(config["data"]["end"], RAW, config)
    return config, data, build_v4_signals(data, config)


# What the pages ask for ------------------------------------------------------------------------
def coverage():
    index, rows = load_json(XRAY / "index.json"), []
    for row in index["stocks"]:
        page = load_json(XRAY / row["file"])
        rows.append({**company(row["stock"]), "action": row["action"], "close": row["close"], "weight": row["place_now"],
                     "target": row["place_wanted"], "level": row["what_proves_it_wrong"], "broken": row["level_broken"],
                     "year": page["4_why_it_moved"]["returns"]["one year"], "seal": weekly(page["chart"]["close"])})
    return {"as_of": index["uses_data_until"], "decided_on": index["last_decision_day"], "companies": rows, "volatility": volatility(index["uses_data_until"])}


def volatility(day):
    """India VIX and its rank among the past 252 sessions. The only market measure in the rules."""
    _, data, signals = dataset()
    day = data.days[data.days <= day][-1]
    rank = signals.factors["fear"].value.loc[day].iloc[0]
    return {"level": round(float(data.vix.loc[:day].iloc[-1]), 1), "rank": round(float(rank), 3), "high": bool(signals.fear_high.loc[day])}


def company_page(symbol):
    about = company(symbol)
    page = load_json(XRAY / f"{symbol}.json")
    return {**about, "page": page, "seal": weekly(page["chart"]["close"]), "volatility": volatility(page["uses_data_until"])}


def review_day(date, symbol):
    company(symbol)
    _, data, _ = dataset()
    try:
        wanted = pd.Timestamp(date)
    except ValueError as error:
        raise BadRequest("That is not a date.") from error
    if not pd.Timestamp(FIRST_REVIEW) <= wanted <= data.days[-1]:
        raise BadRequest(f"Choose a date from {pd.Timestamp(FIRST_REVIEW):%d %B %Y} to {data.days[-1]:%d %B %Y}.")
    return data.days[data.days <= wanted][-1]


@lru_cache(maxsize=64)
def pages_as_of(day):
    return make_pages(RAW, day, with_company=False)[0]


def review(date, symbol):
    """The company page as it was on a past day. Nothing after that day is loaded to make it."""
    day = str(review_day(date, symbol).date())
    page = pages_as_of(day)[symbol]
    return {**company(symbol), "page": page, "seal": weekly(page["chart"]["close"]), "volatility": volatility(day)}


def outcome(date, symbol):
    """The next 60 sessions, and what the rules did in this company. Asked for only after "Show the outcome"."""
    day = review_day(date, symbol)
    config, data, signals = dataset()
    at = data.days.get_loc(day)
    after = data.days[at + 1:at + 1 + OUTCOME_SESSIONS]
    if not len(after):
        raise BadRequest("There are no later prices yet.")
    start = "2024-01-01" if day >= pd.Timestamp("2024-01-01") else "2016-01-01"
    fills = run_v4(data, signals, config, start, str(after[-1].date())).fills
    fills = fills[fills["stock"] == symbol]
    signed = fills["shares"].where(fills["side"] == "buy", -fills["shares"])
    month_day = data.days[min(at + 20, len(data.days) - 1)]
    before, later = int(signed[fills["date"] <= day].sum()), int(signed[fills["date"] <= month_day].sum())
    fills = fills[fills["date"] > day]
    closes = data.close[symbol]
    month = closes.iloc[min(at + 20, len(closes) - 1)]
    return {"dates": [str(d.date()) for d in after], "close": closes.loc[after].round(2).tolist(),
            "month_later": round(float(month), 2), "month_move": round(float(month / closes.loc[day] - 1), 4),
            "shares_before": before, "shares_month_later": later,
            "actions": [{"date": str(f.date.date()), "side": f.side, "price": round(float(f.price), 2),
                         "at_risk_level": f.reason.startswith("level broken")} for f in fills.itertuples()]}


def cases():
    """Historical cases for the review page, always together with the totals of all of them."""
    moments = load_json(XRAY / "moments.json")
    rows = [{**company(row["stock"]), "date": row["xray_date"], "sold_on": row["date"], "sold_at": row["sold_at"], "later": row["price_20_sessions_later"],
             "move": row["move_after"], "net": row["net_rupees"], "helped": helped} for helped, name in ((True, "helped_most"), (False, "hurt_most"))
            for row in moments[name] if row["xray_date"] >= FIRST_REVIEW]
    return {"cases": rows, "all": moments["all_sales"], "share_helped": moments["helped"],
            "first": FIRST_REVIEW, "last": str(dataset()[1].days[-1].date())}


@lru_cache(maxsize=1)
def performance():
    """₹10,00,000 carried through the three test periods, one after the other."""
    daily = pd.read_csv(ROOT / "reports" / "v4_daily_values.csv", parse_dates=["date"])
    names, value, parts = ["strategy", "buy_and_hold", "nifty"], pd.Series(1.0, ["strategy", "buy_and_hold", "nifty"]), []
    for _, part in daily.groupby("period", sort=True):
        curve = part.set_index("date")[names] / 1_000_000 * value
        parts.append(curve)
        value = curve.iloc[-1]
    joined = pd.concat(parts).ffill() * 1_000_000  # Yahoo has no Nifty value on a few days, so the last one is shown
    fall = joined / joined.cummax() - 1
    years = pd.read_csv(ROOT / "reports" / "every_year_all_versions.csv")
    periods = []
    for period in daily["period"].unique():
        metrics = load_json(ROOT / "results" / "v4" / period / "metrics.json")
        periods.append({"period": period, "invested": metrics["average_invested"], "costs": metrics["fees"] + metrics["slippage"],
                        **{name: {key: metrics["comparisons"][name]["without_interest"][key] for key in ("total_return", "max_drawdown", "calmar")} for name in names}})
    checks = [ok for p in daily["period"].unique() for ok in load_json(ROOT / "results" / "v4" / p / "metrics.json")["checks"].values()]
    # One point for every five sessions, counted back from the last day. The decline keeps the worst day of each group.
    group = (np.arange(len(joined))[::-1] // 5)[::-1]
    weeks, deepest = joined[::-1].iloc[::5][::-1], fall.groupby(group, sort=False).min()
    return {"dates": [str(d.date()) for d in weeks.index], "value": weeks.round(0).to_dict("list"), "fall": deepest.round(4).to_dict("list"),
            "final": joined.iloc[-1].round(0).to_dict(), "largest_fall": fall.min().round(4).to_dict(), "periods": periods,
            "years": [{"year": int(r["year"]), "strategy": r["V4"], "buy_and_hold": r["Same ten stocks, held"], "nifty": r["Nifty 50"]} for _, r in years.iterrows()],
            "criteria_met": sum(checks), "criteria": len(checks), "published": published()}


def published():
    """Views written to a file before the next market open."""
    rows = []
    for path in sorted((ROOT / "forward" / "v4").glob("after_*.json"), reverse=True):
        view = load_json(path)
        rows.append({"written_at": view["written_at"], "data_until": view["uses_data_until"], "fingerprint": view["config_sha256"][:16],
                     "file": f"forward/v4/{path.name}"})
    return rows


# Factor Lab ------------------------------------------------------------------------------------
LAB_RULES = {"half": ("Sell half at the risk level", "no half sale when the level breaks"), "volatility": ("Raise weights when volatility is high", "no fear rule"),
             "dip": ("Raise the weight below the 50-day average in a rising trend", "no dip rule"), "delivery": ("Follow delivery", "no delivery rule")}
LAB_LIMITS = {"weight": ("Standard weight", "%", 5, 10, 0.5), "distance": ("Risk level, times the average daily range", "", 2, 8, 0.5)}


def lab():
    """The rules that can be switched off and the limits that can be moved, with their published values."""
    config = load_config(FROZEN_V4)
    published = {"weight": config["places"]["normal"] * 100, "distance": config["places"]["level_atr"]}
    return {"rules": [{"id": key, "name": name} for key, (name, _) in LAB_RULES.items()], "until": str(lab_dataset()[1].days[-1].date()),
            "limits": [{"id": key, "name": name, "unit": unit, "low": low, "high": high, "step": step, "value": round(published[key], 2)}
                       for key, (name, unit, low, high, step) in LAB_LIMITS.items()]}


@lru_cache(maxsize=1)
def lab_dataset():
    """Prices up to the end of 2023 only. Nothing later is loaded, so the lab cannot use it."""
    config = load_config(FROZEN_V4)
    data = load_dataset(config["periods"]["proofs"][1], RAW, config)
    return config, data, build_v4_signals(data, config)


@lru_cache(maxsize=64)
def trial(off, weight, distance):
    """The rules with some of them switched off, exactly as in the saved proofs. Nothing is written to disk."""
    config, data, signals = lab_dataset()
    places = {"normal": weight / 100, "level_atr": distance}
    for key in off:
        places.update(CASES[LAB_RULES[key][1]])
    config = changed(config, "places", **places)
    start, end = config["periods"]["proofs"]
    result = run_v4(data, signals, config, start, end)
    table, curves, invested = compare(data, result, config, start, end)
    numbers = {name: part["without_interest"] for name, part in table.items()}
    years = period_returns(curves["strategy"], config["places"]["start_capital"], "YE")
    return numbers, {"orders": len(result.fills), "invested": invested}, curves["strategy"], years


def lab_limit(query, key):
    name, unit, low, high, _ = LAB_LIMITS[key]
    try:
        value = float(query[key])
    except ValueError as error:
        raise BadRequest(f"{name} must be a number.") from error
    if not low <= value <= high:
        raise BadRequest(f"{name} must be between {low}{unit} and {high}{unit}.")
    return round(value, 2)


def lab_result(query):
    """The tested rules beside the published ones, 2016 to 2023."""
    off = tuple(key for key in query.get("off", "").split(",") if key)
    if any(key not in LAB_RULES for key in off):
        raise BadRequest("That is not one of the rules.")
    wanted = (tuple(sorted(set(off))), lab_limit(query, "weight"), lab_limit(query, "distance"))
    normal = ((), *(limit["value"] for limit in lab()["limits"]))
    (before, count, curve, years), (after, new_count, new_curve, new_years) = trial(*normal), trial(*wanted)
    rows = [("Total return", "return", before["strategy"]["total_return"], after["strategy"]["total_return"]),
            ("Largest decline", "decline", before["strategy"]["max_drawdown"], after["strategy"]["max_drawdown"]),
            ("Yearly return divided by largest decline", "ratio", before["strategy"]["calmar"], after["strategy"]["calmar"]),
            ("Purchases and sales", "count", count["orders"], new_count["orders"]),
            ("Average share invested", "share", count["invested"], new_count["invested"])]
    weeks = curve[::-1].iloc[::5][::-1].index  # one point for every five sessions, counted back from the last day
    return {"changed": wanted != normal, "measures": [{"name": name, "kind": kind, "published": old, "tested": new, "difference": new - old} for name, kind, old, new in rows],
            "held": {key: before["buy_and_hold"][key] for key in ("total_return", "max_drawdown")}, "dates": [str(day.date()) for day in weeks],
            "value": {"published": curve.loc[weeks].round(0).tolist(), "tested": new_curve.loc[weeks].round(0).tolist()},
            "years": [{"year": day.year, "published": float(old), "tested": float(new)} for (day, old), new in zip(years.items(), new_years)]}


ROUTES = {"/api/coverage": lambda q: coverage(), "/api/company": lambda q: company_page(q["symbol"]), "/api/cases": lambda q: cases(),
          "/api/review": lambda q: review(q["date"], q["symbol"]), "/api/outcome": lambda q: outcome(q["date"], q["symbol"]),
          "/api/performance": lambda q: performance(), "/api/lab": lambda q: lab(), "/api/lab-result": lab_result}


def answer(address):
    """Turns an address into (status, content type, bytes)."""
    parts = urlparse(address)
    if parts.path in ROUTES:
        query = {key: values[0] for key, values in parse_qs(parts.query).items()}
        try:
            status, body = 200, ROUTES[parts.path](query)
        except (BadRequest, KeyError) as error:
            status, body = 400, {"error": str(error).strip("'") if isinstance(error, BadRequest) else "Something is missing in the request."}
        return status, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
    name = "index.html" if parts.path == "/" else parts.path.lstrip("/")
    path = (STATIC / name).resolve()
    if path.parent != STATIC.resolve() or not path.is_file():  # only files directly inside static/
        return 404, "text/plain; charset=utf-8", b"Not found"
    return 200, TYPES.get(path.suffix, "application/octet-stream"), path.read_bytes()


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


def run():
    print(f"Fivefold is open at http://localhost:{PORT}  (press Ctrl+C to stop)")
    dataset()  # load the prices once, so the first review is quick
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()  # only this computer can open it
