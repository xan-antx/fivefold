"""An X-ray for one stock: the answer, levels, plan, why it moved, news, track record and an honest confidence line.

Everything is a template filled with real numbers. No AI writes or decides anything here.
"""
from datetime import datetime

import numpy as np
import pandas as pd
import yfinance as yf

from . import indicators as ind
from .config import OLD, RAW, ROOT, load_config
from .data import load_dataset
from .engine import equal_parts
from .pipeline import load_json, save_json
from .v4 import FROZEN_V4, PERIODS, build_v4_signals, run_v4

OUT = ROOT / "reports" / "xray"
MODEL_START = "2024-01-01"
AHEAD = {"one month": 20, "three months": 60}   # sessions
# A headline is shown only if it names the company. Yahoo mixes up State Bank of India with Japan's SBI, for example.
COMPANY_NAMES = {"RELIANCE": ["Reliance Industries", "Reliance Jio", "Reliance Retail"], "HDFCBANK": ["HDFC Bank"], "ICICIBANK": ["ICICI Bank"],
                 "SBIN": ["State Bank of India"], "INFY": ["Infosys"], "TCS": ["Tata Consultancy", "TCS"], "ITC": ["ITC Ltd", "ITC Limited"],
                 "HINDUNILVR": ["Hindustan Unilever"], "LT": ["Larsen & Toubro", "Larsen and Toubro"], "BHARTIARTL": ["Bharti Airtel"]}
ENOUGH = 20                                     # fewer past cases than this say very little


def money(value):
    return f"₹{value:,.2f}"


def number(value, digits=4):
    """JSON has no "not a number", so missing values become null."""
    return None if value is None or pd.isna(value) else round(float(value), digits)


# Track record ----------------------------------------------------------------------------------
def looks(data, signals):
    """Describes every stock on every day with three words: trend, place against the 50-day average, and fear."""
    trend = signals.factors["trend"].vote.replace({1: "uptrend", 0: "mixed trend", -1: "downtrend"})
    fast = (data.close > ind.ema(data.close, 50)).replace({True: "above its 50-day average", False: "below its 50-day average"})
    fear = signals.factors["fear"].vote.replace({1: "low fear", 0: "ordinary fear", -1: "high fear"})
    return trend, fast, fear


def past_cases(config, latest_folder, end):
    """One row per stock and week since 2010: how it looked, and what it did next."""
    rows = []
    for folder, first, last in ((OLD, "2010-01-01", "2015-12-31"), (latest_folder, "2016-01-01", end)):
        data = load_dataset(last, folder, config)
        signals = build_v4_signals(data, config)
        trend, fast, fear = looks(data, signals)
        weeks = data.days[signals.decide.to_numpy() & (data.days >= first)]
        for stock in data.close.columns:
            table = pd.DataFrame({"trend": trend.loc[weeks, stock], "fast": fast.loc[weeks, stock], "fear": fear.loc[weeks, stock]})
            for name, sessions in AHEAD.items():
                table[name] = (data.open[stock].shift(-sessions - 1) / data.open[stock].shift(-1) - 1).loc[weeks]
            rows.append(table.assign(stock=stock))
    return pd.concat(rows).rename_axis("date").reset_index()


def confidence(cases, ordinary, sessions):
    """Is the difference from ordinary weeks larger than luck would give? Weekly cases overlap, so they count for less."""
    independent = len(cases) * 5 / sessions
    if len(cases) < ENOUGH or independent < 3:
        return "too few cases", "There are too few similar cases to say anything."
    compared = f"After similar weeks the average was {cases.mean():+.1%}, against {ordinary.mean():+.1%} after an ordinary week."
    distance = (cases.mean() - ordinary.mean()) / (ordinary.std() / np.sqrt(independent))
    if abs(distance) < 1:
        return "no clear edge", f"No clear edge. {compared} A difference this small is often luck."
    side = "Better" if distance > 0 else "Worse"
    if abs(distance) < 2:
        return "weak", f"{side} than usual, but only a weak sign. {compared} Luck could explain it."
    return "noticeable", f"{side} than usual in the past. {compared} It may still not repeat."


def track_record(cases, stock, look):
    own = cases[cases["stock"] == stock]
    alike = own[(own["trend"] == look[0]) & (own["fast"] == look[1]) & (own["fear"] == look[2])]
    words = list(look)
    if alike["one month"].count() < ENOUGH:  # drop the least important word to find more cases
        alike, words = own[(own["trend"] == look[0]) & (own["fast"] == look[1])], words[:2]
    done = alike.dropna(subset=["one month"])
    record = {"looks_like": ", ".join(words), "since": "2010", "periods": {},
              # one dot per similar week, for the picture: the date and the return of the month after it
              "dots": [[str(day.date()), number(value)] for day, value in zip(done["date"], done["one month"])]}
    for name, sessions in AHEAD.items():
        past, ordinary = alike[name].dropna(), own[name].dropna()
        level, sentence = confidence(past, ordinary, sessions)
        record["periods"][name] = {
            "similar_weeks": len(past), "rose": number((past > 0).mean()), "average": number(past.mean()),
            "middle": number(past.median()), "worst": number(past.min()), "best": number(past.max()),
            "ordinary_week_rose": number((ordinary > 0).mean()), "ordinary_week_average": number(ordinary.mean()),
            "confidence": level, "in_words": sentence}
    return record


# Today -----------------------------------------------------------------------------------------
def target_or_stop(folder, end, config, distances, times):
    """In the past, which came first: the target or the stop loss? One try for every week since 2010.

    `distances` says how far each stock's stop loss is today, in usual daily moves. The target is `times` as far.
    If both were touched on one day, it counts as the stop loss. Tries that are still open are left out.
    `sessions` says how long it took: a quick case (1 in 4), the middle one, and a slow case (1 in 4).
    """
    wins, waits = {stock: 0 for stock in distances}, {stock: [] for stock in distances}
    for source, first, last in ((OLD, "2010-01-01", "2015-12-31"), (folder, "2016-01-01", end)):
        data = load_dataset(last, source, config)
        signals = build_v4_signals(data, config)
        weeks = np.flatnonzero(signals.decide.to_numpy() & (data.days >= first))
        for stock, distance in distances.items():
            opens, highs, lows = (table[stock].to_numpy() for table in (data.open, data.high, data.low))
            atr = signals.atr[stock].to_numpy()
            for i in weeks[weeks + 1 < len(opens)]:
                risk = distance * atr[i]
                stopped = np.flatnonzero(lows[i + 1:] <= opens[i + 1] - risk)
                reached = np.flatnonzero(highs[i + 1:] >= opens[i + 1] + times * risk)
                if len(stopped) or len(reached):
                    waits[stock].append(min(list(stopped[:1]) + list(reached[:1])) + 1)
                    wins[stock] += bool(len(reached)) and (not len(stopped) or reached[0] < stopped[0])
    return {stock: {"tries": len(days), "target_first": number(wins[stock] / len(days)) if days else None,
                    "sessions": [int(n) for n in np.percentile(days, [25, 50, 75])] if days else None} for stock, days in waits.items()}


def levels(data, stock, atr):
    close, day = data.close[stock], data.days[-1]
    price, recent, year = close.iloc[-1], slice(-60, None), slice(-252, None)
    lines = {"200-day average": ind.ema(close, 200).iloc[-1], "50-day average": ind.ema(close, 50).iloc[-1],
             "lowest price in 60 sessions": data.low[stock].iloc[recent].min(),
             "highest price in 60 sessions": data.high[stock].iloc[recent].max(),
             "lowest price in a year": data.low[stock].iloc[year].min(), "highest price in a year": data.high[stock].iloc[year].max()}
    rows = [{"name": name, "price": number(value, 2), "distance": number(value / price - 1)} for name, value in lines.items()]
    return {"close": number(price, 2), "date": str(day.date()),
            "support": sorted((r for r in rows if r["price"] < price), key=lambda r: -r["price"]),
            "resistance": sorted((r for r in rows if r["price"] >= price), key=lambda r: r["price"]),
            "usual_daily_move_rupees": number(atr, 2), "usual_daily_move": number(atr / price)}


def why_it_moved(data, stock, count=3):
    """The largest moves of the last 60 sessions, next to the Nifty, volume and delivery of that day."""
    move, market = data.close[stock].pct_change(), data.nifty["close"].pct_change(fill_method=None)
    volume = data.volume[stock] / data.volume[stock].shift(1).rolling(20).mean()
    delivery = data.delivery[stock] / data.delivery[stock].shift(1).rolling(60).mean()
    rows = []
    for day in move.iloc[-60:].abs().nlargest(count).index:
        nifty = market.get(day, np.nan)
        if pd.isna(nifty):
            words = "There is no Nifty number for this day."
        elif abs(move[day] - nifty) < abs(move[day]) / 2:
            words = f"Mostly the whole market: the Nifty moved {nifty:+.1%} that day."
        else:
            words = f"Mostly the stock itself: the Nifty moved only {nifty:+.1%} that day." if abs(nifty) < abs(move[day]) \
                else f"Different from the market: the Nifty moved {nifty:+.1%} that day."
        words += f" Volume was {volume[day]:.1f} times normal and delivery {delivery[day]:.1f} times normal."
        rows.append({"date": str(day.date()), "move": number(move[day]), "nifty_move": number(nifty),
                     "volume_times_normal": number(volume[day], 2), "delivery_times_normal": number(delivery[day], 2), "in_words": words})
    return rows


def returns(data, stock):
    close, nifty = data.close[stock], data.nifty["close"].ffill()
    return {name: {"stock": number(close.iloc[-1] / close.iloc[-1 - n] - 1), "nifty": number(nifty.iloc[-1] / nifty.iloc[-1 - n] - 1)}
            for name, n in (("one week", 5), ("one month", 21), ("six months", 126), ("one year", 252))}


def names_the_company(stock, content):
    text = f"{content.get('title') or ''} {content.get('summary') or ''}"
    return any(name in text for name in COMPANY_NAMES[stock])


def company_today(stock):
    """Company numbers and headlines of today, with source and time. They never vote: we have no old record of them."""
    facts = {"source": "Yahoo Finance", "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
             "used_in_the_decision": False, "numbers": {}, "news": [], "problem": None}
    keys = {"market value in rupees": "marketCap", "price to earnings": "trailingPE", "price to book": "priceToBook",
            "return on equity": "returnOnEquity", "revenue growth": "revenueGrowth", "earnings growth": "earningsGrowth",
            "profit margin": "profitMargins"}
    try:
        ticker = yf.Ticker(f"{stock}.NS")
        info = ticker.info
        facts["sector"] = info.get("sector")
        facts["numbers"] = {name: number(info.get(key)) for name, key in keys.items()}
        for item in ticker.news:
            content = item.get("content", item)
            if not names_the_company(stock, content):
                continue
            link = (content.get("canonicalUrl") or {}).get("url") or content.get("link")
            facts["news"].append({"title": content.get("title"), "publisher": (content.get("provider") or {}).get("displayName"),
                                  "published": content.get("pubDate"), "link": link})
    except Exception as error:  # the X-ray must still work when this outside source does not
        facts["problem"] = f"Could not be read: {type(error).__name__}"
    return facts


def plan(row, data, signals, stock, config):
    """What V4 does with this stock at the next open, for a model account of 10 lakh."""
    rules, price = config["places"], data.close[stock].iloc[-1]
    level = row["level"]
    if row["broken"]:
        wrong = f"The level of {money(level)} is already broken, so we hold only half. A weekly close above it makes the stock whole again."
    else:
        wrong = f"If the price touches {money(level)}, the idea is wrong for now and half is sold. That is {1 - level / price:.1%} below the last close."
    reasons = [f"Every stock starts with a normal place of {rules['normal']:.0%}."]
    if signals.fear_high.iloc[-1]:
        reasons.append("Market fear is high, which was a better time to buy in the past, so the place grows by 1 point.")
    if signals.dip[stock].iloc[-1]:
        reasons.append("It is a dip inside an uptrend, so the place grows by 2 points.")
    vote = int(signals.delivery[stock].iloc[-1])
    if vote:
        reasons.append(signals.factors["delivery"].reason(data.days[-1], stock) + f" The place changes by {2 * vote:+d} points.")
    if row["broken"]:
        reasons.append("Its level is broken, so only half of the place is used.")
    return {"action": row["action"], "place_now": number(row["now"]), "place_wanted": number(row["target"]),
            "what_proves_it_wrong": number(level, 2), "level_broken": bool(row["broken"]), "what_proves_it_wrong_in_words": wrong,
            "shares_for_a_new_10_lakh_account": int(row["target"] * rules["start_capital"] / price), "reasons": reasons}


def headline(stock, action, now, wanted, look, record):
    words = {"KEEP": f"Keep it as it is, about {now:.0%} of the account.",
             "ADD": f"Add: from {now:.0%} towards {wanted:.0%} of the account.",
             "REDUCE": f"Reduce: from {now:.0%} to {wanted:.0%} of the account."}[action]
    month = record["periods"]["one month"]
    return f"{stock}: {words} It is in {'an' if look[0][0] == 'u' else 'a'} {look[0]}, {look[1]}, with {look[2]}. {month['in_words']}"


def make_pages(folder=RAW, end=None, with_company=True):
    """The ten X-ray pages and the index, using nothing after `end`. This also makes the X-ray of any past day from 2016 on."""
    config = load_config(FROZEN_V4)
    end = end or config["data"]["end"]
    data = load_dataset(end, folder, config)
    signals = build_v4_signals(data, config)
    start = MODEL_START if pd.Timestamp(end) >= pd.Timestamp(MODEL_START) else "2016-01-01"
    model = run_v4(data, signals, config, start, end)
    day, decided = data.days[-1], model.decisions["date"].max()
    trend, fast, fear = looks(data, signals)
    cases = past_cases(config, folder, end)
    index = {"made_at": datetime.now().astimezone().isoformat(timespec="seconds"), "uses_data_until": str(day.date()),
             "last_decision_day": str(decided.date()),
             "about": "V4 rules. A learning project, not investment advice. V4 missed its own pass marks, see V4_REPORT.md.", "stocks": []}
    pages = {}
    for stock in config["universe"]:
        row = model.decisions[(model.decisions["date"] == decided) & (model.decisions["stock"] == stock)].iloc[0].copy()
        holding = model.holdings[stock]
        whole = row["target"] / config["places"]["broken_share"] if row["broken"] else row["target"]
        row["level"], row["broken"] = holding.level, holding.broken  # the level can change after the weekly decision
        look = (trend[stock].iloc[-1], fast[stock].iloc[-1], fear[stock].iloc[-1])
        record = track_record(cases, stock, look)
        page = {"stock": stock, "uses_data_until": str(day.date()),
                "1_answer": {"action": row["action"], "in_one_line": headline(stock, row["action"], row["now"], row["target"], look, record)},
                "2_levels": levels(data, stock, signals.atr[stock].iloc[-1]), "3_plan": plan(row, data, signals, stock, config),
                "4_why_it_moved": {"returns": returns(data, stock), "largest_moves_in_60_sessions": why_it_moved(data, stock)},
                "5_company_today": company_today(stock) if with_company else None,
                "6_track_record": record,
                "7_honest_line": f"{record['periods']['one month']['in_words']} The V4 rules made less than simply holding the ten "
                                 "stocks in every period we tested, but fell less.",
                "agents": {  # what each rule saw on the last decision day
                    "decided_on": str(decided.date()), "dip": bool(signals.dip.at[decided, stock]), "trend": int(signals.factors["trend"].vote.at[decided, stock]),
                    "delivery_vote": int(signals.delivery.at[decided, stock]), "delivery_ratio": number(signals.factors["delivery"].value.at[decided, stock], 2),
                    "volatility_rank": number(signals.factors["fear"].value.at[decided, stock], 2), "volatility_high": bool(signals.fear_high.at[decided])},
                "chart": {"dates": [str(d.date()) for d in data.days[-250:]], "close": data.close[stock].iloc[-250:].round(2).tolist(),
                          "average_50": ind.ema(data.close[stock], 50).iloc[-250:].round(2).tolist(),
                          "average_200": ind.ema(data.close[stock], 200).iloc[-250:].round(2).tolist()}}
        pages[stock] = page
        index["stocks"].append({"stock": stock, "file": f"{stock}.json", "action": row["action"], "close": page["2_levels"]["close"],
                                "place_now": number(row["now"]), "place_wanted": number(row["target"]), "place_if_whole": number(whole),
                                "usual_daily_move": number(signals.atr[stock].iloc[-1], 2),
                                "what_proves_it_wrong": number(row["level"], 2), "level_broken": bool(row["broken"]),
                                "confidence": record["periods"]["one month"]["confidence"], "in_one_line": page["1_answer"]["in_one_line"]})
    return pages, index


def build_all(folder=RAW, end=None, with_company=True):
    """Writes one file for each of the ten stocks and an index. Returns the index."""
    pages, index = make_pages(folder, end, with_company)
    for stock, page in pages.items():
        company, before = page["5_company_today"], load_json(OUT / f"{stock}.json")
        if company and not any(company["numbers"].values()) and before and before["5_company_today"]:
            page["5_company_today"] = before["5_company_today"]  # the source did not answer: keep the last numbers, with their date
        save_json(page, OUT / f"{stock}.json")
    save_json(index, OUT / "index.json")
    return index


def broken_levels():
    """Every time V4 sold half since 2010, and what that was worth 20 sessions later.

    `net_rupees` counts the sale and every later purchase or sale of the same stock in those 20 sessions, against
    simply keeping the shares. Counting only the sale would flatter the rule, because it often buys back soon.
    """
    config, rows = load_config(FROZEN_V4), []
    for period, (start, end, folder) in PERIODS.items():
        data = load_dataset(end, folder, config)
        fills = run_v4(data, build_v4_signals(data, config), config, start, end).fills
        fills["signed"] = fills["shares"].where(fills["side"] == "buy", -fills["shares"])
        for sale in fills[fills["reason"] == "level broken, half sold"].itertuples():
            i = data.days.get_loc(sale.date)
            if i + 20 >= len(data.days):
                continue
            later, last = data.close[sale.stock].iloc[i + 20], data.days[i + 20]
            own = fills[fills["stock"] == sale.stock]
            window = own[(own["date"] >= sale.date) & (own["date"] <= last)]
            before = own.loc[own["date"] < sale.date, "signed"].sum()
            rows.append({"stock": sale.stock, "date": str(sale.date.date()), "xray_date": str(data.days[i - 1].date()), "period": period,
                         "sold_at": number(sale.price, 2), "price_20_sessions_later": number(later, 2), "move_after": number(later / sale.price - 1),
                         "shares_before": int(before), "shares_20_sessions_later": int(before + window["signed"].sum()),
                         "net_rupees": round(float((window["signed"] * (later - window["price"]) - window["fees"]).sum()))})
    table = pd.DataFrame(rows)
    return {"about": "Hand-picked by net effect: the 6 cases that helped most and the 6 that hurt most. Always show the totals with them.",
            "all_sales": len(table), "helped": number((table["net_rupees"] > 0).mean()), "stock_was_lower_later": number((table["move_after"] < 0).mean()),
            "average_move_after": number(table["move_after"].mean()), "sum_net_rupees": int(table["net_rupees"].sum()),
            "helped_most": table.nlargest(6, "net_rupees").to_dict("records"), "hurt_most": table.nsmallest(6, "net_rupees").to_dict("records")}


def score_forward(data, config, start, end):
    """Value of 10 lakh in V4 and in simple holding since the start of the forward test."""
    result = run_v4(data, build_v4_signals(data, config), config, start, end)
    if result.equity.empty:
        return result, None
    left, value = equal_parts(data, config, start, end)
    return result, {"V4": float(result.equity["equity"].iloc[-1]), "Same stocks, held": float((value + left).iloc[-1])}
