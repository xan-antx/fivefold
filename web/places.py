"""V4 and the X-ray. Today's pages come from reports/xray/. Past days replay V4 with data up to that day only."""
import re
from functools import lru_cache

import pandas as pd

from fivefold import indicators as ind
from fivefold import xray
from fivefold.config import LIVE, RAW, ROOT
from fivefold.data import load_dataset
from fivefold.pipeline import load_json
from fivefold.v4 import PERIODS, build_v4_signals, run_v4

from .replay import candles, gauge, scale
from .saved import read_run
from .settings import SITE, NotFound, config_for

XRAY = ROOT / "reports" / "xray"
COUNT = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
ACTIONS = ["ADD", "REDUCE", "KEEP"]
CASES_START = pd.Timestamp("2016-01-01")  # before this, the record of similar weeks would read later years
MONTH, QUARTER = xray.AHEAD.values()      # 20 and 60 sessions, as in the X-ray


def minus(text):
    """A real minus sign before numbers. Hyphens inside words stay."""
    return re.sub(r"(?<![\w])-(?=[\d₹])", "\u2212", re.sub(r"[+-]0\.0%", "0.0%", str(text)))


# Reading the X-ray files -----------------------------------------------------------------------
def read_xray(stock):
    page = load_json(XRAY / f"{stock}.json") if stock in SITE["stock_names"] else None
    if page is None:
        raise NotFound(f"There is no X-ray for {stock!r}. The ten X-ray stocks are in reports/xray/.")
    return page


def made_at():
    """When the X-ray files were written. A new time means new pages."""
    index = load_json(XRAY / "index.json")
    if index is None:
        raise NotFound("There are no X-ray files yet. Run python run.py xray.")
    return index["made_at"]


def answer_parts(line):
    """Splits "SBIN: Add: from 6% ... It is in ... No clear edge ..." into the answer, how it looks, and the past."""
    answer, looks, past = line.split(": ", 1)[1].split(". ", 2)
    return {"answer": answer + ".", "looks": looks + ".", "past": minus(past)}


def headline(cards):
    names = {action: [card["company"] for card in cards if card["action"] == action] for action in ACTIONS}
    parts = [f"{word} {' and '.join(filter(None, [', '.join(found[:-1]), found[-1]]))}." for action, word in (("ADD", "Add"), ("REDUCE", "Reduce"))
             if (found := names[action])]
    keep = len(names["KEEP"])
    if not parts:
        return f"Nothing to do. Keep all {COUNT[keep]} as they are."
    return " ".join(parts) + (f" Keep the other {COUNT[keep]}." if keep else "")


def today():
    """The list of ten stocks from reports/xray/index.json, and the market mood of the same day."""
    index = load_json(XRAY / "index.json")
    if index is None:
        raise NotFound("There are no X-ray files yet. Run python run.py xray.")
    cards = []
    for row in index["stocks"]:
        page, stock = read_xray(row["stock"]), row["stock"]
        close, month = page["chart"]["close"], record_view(page["6_track_record"])["periods"][0]
        cards.append({**row, "company": SITE["stock_names"][stock], "day_change": close[-1] / close[-2] - 1, "looks_like": page["6_track_record"]["looks_like"],
                      "to_level": row["what_proves_it_wrong"] / row["close"] - 1, "similar_weeks": month["similar_weeks"], "average": month["average"],
                      "ordinary": month["ordinary_week_average"], "month_change": page["4_why_it_moved"]["returns"]["one month"]["stock"]})
    cards.sort(key=lambda card: ACTIONS.index(card["action"]))
    top = max(max(card["place_now"], card["place_wanted"]) for card in cards) * 1.1
    for card in cards:
        card["bars"] = {"now": card["place_now"] / top, "wanted": card["place_wanted"] / top}
    day = pd.Timestamp(index["uses_data_until"])
    period = list(PERIODS)[-1]
    metrics = read_run("v4_2024")[0]
    return {"date": day, "made_at": index["made_at"], "last_decision_day": index["last_decision_day"], "headline": headline(cards), "cards": cards,
            "count": {action: sum(card["action"] == action for card in cards) for action in ACTIONS}, "mood": mood(replay(period, day, folder_for(day))),
            "honest": {"run": "v4_2024", "ours": metrics["strategy"]["total_return"], "held": metrics["buy_and_hold"]["total_return"],
                       "our_fall": metrics["strategy"]["max_drawdown"], "held_fall": metrics["buy_and_hold"]["max_drawdown"]}}


def folder_for(day):
    """The evening X-ray uses data/live. The saved history ends earlier."""
    return LIVE if day > pd.Timestamp(PERIODS[list(PERIODS)[-1]][1]) and (LIVE / "manifest.json").exists() else RAW


def safe_news(items):
    """Headlines come from outside, so only normal web links are passed on."""
    return [item for item in items if str(item.get("link") or "").startswith(("https://", "http://"))]


def ladder(levels, wrong, broken):
    """Every level of the X-ray on one scale, highest first, with the last close between them."""
    rows = [{**row, "kind": kind} for kind in ("resistance", "support") for row in levels[kind]]
    close = levels["close"]
    rows.append({"name": "What proves it wrong" if not broken else "Broken level: whole again above it", "price": wrong, "distance": wrong / close - 1, "kind": "wrong"})
    rows.append({"name": "Last close", "price": close, "distance": 0, "kind": "close"})
    rows.sort(key=lambda row: (-row["price"], row["kind"] != "resistance"))
    merged = []
    for row in rows:  # two names for the same price become one line
        if merged and merged[-1]["price"] == row["price"] and merged[-1]["kind"] == row["kind"]:
            merged[-1]["name"] += f", and {row['name']}"
        else:
            merged.append(dict(row))
    return merged


@lru_cache(32)
def stock_page(stock, made_at):
    """The seven parts of one X-ray file, plus candles, our buys and sales, and the weekly level. `made_at` renews the cache."""
    page = read_xray(stock)
    day = pd.Timestamp(page["uses_data_until"])
    run = replay(list(PERIODS)[-1], day, folder_for(day))
    config, plan, company = config_for("v4"), page["3_plan"], page["5_company_today"]
    first = pd.Timestamp(page["chart"]["dates"][0])
    returns = page["4_why_it_moved"]["returns"]
    reach = max(abs(value) for row in returns.values() for value in row.values() if value is not None)
    shares = run.result.holdings[stock]
    return {"stock": stock, "company": SITE["stock_names"][stock], "date": day, "made_at": made_at,
            "action": page["1_answer"]["action"], **answer_parts(page["1_answer"]["in_one_line"]),
            "levels": page["2_levels"], "ladder": ladder(page["2_levels"], plan["what_proves_it_wrong"], plan["level_broken"]),
            "day_change": page["chart"]["close"][-1] / page["chart"]["close"][-2] - 1, "plan": plan, "normal": config["places"]["normal"],
            "shares_now": shares.shares,
            "returns": [{"name": name, **row, "bars": {who: value / reach for who, value in row.items() if value is not None}} for name, row in returns.items()],
            "moves": [{**row, "in_words": minus(row["in_words"])} for row in page["4_why_it_moved"]["largest_moves_in_60_sessions"]],
            "company_today": {**company, "news": safe_news(company["news"])} if company else None,
            "record": record_view(page["6_track_record"]), "honest": minus(page["7_honest_line"]),
            "candles": candles(run.data, stock, first), "averages": [{"name": name, "points": list(map(list, zip(page["chart"]["dates"], page["chart"][key])))}
                                                                     for name, key in (("50-day average", "average_50"), ("200-day average", "average_200"))],
            "level_path": level_path(run, stock, first), "fills": fill_marks(run.result.fills, stock, first)}


def exact_averages(row):
    """The file rounds its averages, but its sentence holds the exact ones. Using those keeps both the same on screen."""
    found = [float(text) / 100 for text in re.findall(r"([+-]\d+\.\d)%", row["in_words"])]
    return {"average": found[0], "ordinary_week_average": found[1]} if len(found) == 2 else {}


def record_view(record):
    """Adds the scale for the picture: worst, average and best month after similar weeks."""
    periods = []
    for name, row in record["periods"].items():
        row = {**row, **exact_averages(row)}
        marks = None
        if row["average"] is not None:
            zero, worst, best, average, ordinary = scale([0, row["worst"], row["best"], row["average"], row["ordinary_week_average"]])
            marks = {"zero": zero, "worst": worst, "best": best, "average": average, "ordinary": ordinary}
        periods.append({"name": name, **row, "in_words": minus(row["in_words"]), "marks": marks})
    return {"looks_like": record["looks_like"], "since": record["since"], "periods": periods}


# Replaying V4 ------------------------------------------------------------------------------------
class Run:
    """V4 from the start of a period to one day. Later rows are never read from the files."""

    def __init__(self, period, day, folder):
        self.config, self.period, self.start = config_for("v4"), period, PERIODS[period][0]
        self.data = load_dataset(day, folder, self.config)
        self.signals = build_v4_signals(self.data, self.config)
        self.result = run_v4(self.data, self.signals, self.config, self.start, day)
        self.day = self.data.days[-1]


@lru_cache(48)
def replay(period, day, folder=None):
    return Run(period, day, folder or PERIODS[period][2])


@lru_cache(1)
def calendar():
    """Every trading day of the three periods. Only the dates are read here, never a price."""
    parts = []
    for start, end, folder in PERIODS.values():
        days = pd.DatetimeIndex(pd.read_csv(folder / "SBIN.csv", usecols=["date"], parse_dates=["date"])["date"])
        fixes = pd.read_csv(folder / "corrections.csv", parse_dates=["date"])
        days = days.difference(fixes.loc[(fixes["action"] == "drop") & (fixes["stock"] == "SBIN"), "date"])
        parts.append(days[(days >= start) & (days <= end)])
    return parts[0].append(parts[1:])


def move_to(date, step=0):
    days = calendar()
    place = min(len(days) - 1, max(0, max(0, days.searchsorted(pd.Timestamp(date), side="right") - 1) + step))
    return days[place], {"back": place > 0, "forward": place < len(days) - 1, "first": days[0], "last": days[-1]}


def find_period(day):
    return next(name for name, (start, end, _) in PERIODS.items() if pd.Timestamp(start) <= day <= pd.Timestamp(end))


def mood(run):
    """V4 uses only one market signal: fear. High fear makes every place a little bigger."""
    day, rules, fear = run.day, run.config["factors"], run.signals.factors["fear"]
    stock, nifty = run.data.close.columns[0], run.data.nifty["close"].dropna()
    vote, days = int(fear.vote.at[day, stock]), rules["trend"]["slow_ema"]
    average = ind.ema(nifty, days)
    return {"word": {1: "Calm", 0: "Ordinary", -1: "Fearful"}[vote],
            "effect": f"Fear is high, so every place grows by {run.config['places']['fear_extra'] * 100:.0f} point." if vote == -1 else "Fear is not high, so it changes no place.",
            "fear": {"reason": fear.reason(day, stock), "gauge": gauge("fear", fear.value.at[day, stock], rules)},
            "nifty": {"close": nifty.iloc[-1], "gap": nifty.iloc[-1] / average.iloc[-1] - 1, "days": days}}


def level_path(run, stock, first):
    """The level after each weekly decision, from the list of decisions. It is dashed in the chart."""
    rows = run.result.decisions
    rows = rows[(rows["stock"] == stock) & (rows["date"] >= first) & rows["level"].notna()]
    path = [[row["date"], row["level"]] for _, row in rows.iterrows()]
    holding = run.result.holdings[stock]
    if path and path[-1][0] < run.day and holding.shares:
        path.append([run.day, holding.level])
    return path


def fill_marks(fills, stock, first):
    mine = fills[(fills["stock"] == stock) & (fills["date"] >= first)]
    return [{"date": row["date"], "side": row["side"], "shares": row["shares"], "price": row["price"], "reason": row["reason"]} for _, row in mine.iterrows()]


def day_cards(run):
    """All ten decisions of the last weekly close, with the level as it is today."""
    decided = run.result.decisions["date"].max()
    rows = run.result.decisions[run.result.decisions["date"] == decided]
    closes, cards = run.data.close.ffill(), []
    for _, row in rows.iterrows():
        holding, stock = run.result.holdings[row["stock"]], row["stock"]
        row = row.copy()
        row["level"], row["broken"] = holding.level if holding.shares else None, holding.broken
        cards.append({"stock": stock, "company": SITE["stock_names"][stock], "action": row["action"], "close": closes[stock].iloc[-1],
                      "day_change": closes[stock].pct_change().iloc[-1], "place_now": row["now"], "place_wanted": row["target"],
                      "level": row["level"], "level_broken": bool(row["broken"]), "row": row})
    cards.sort(key=lambda card: ACTIONS.index(card["action"]))
    return decided, cards


def moment(date, step, stock, with_record=True, sessions_back=130):
    """One past day of V4. Every number is computed from data up to that day only."""
    day, moves = move_to(date, step)
    period = find_period(day)
    run = replay(period, day)
    if stock not in run.data.close.columns:
        raise NotFound(f"{stock!r} is not one of the ten stocks.")
    decided, cards = day_cards(run)
    known = run.data.days[-min(len(run.data.days), sessions_back)]
    card = next(card for card in cards if card["stock"] == stock)
    if card["level"] is not None:
        card["plan"] = xray.plan(card["row"], run.data, run.signals, stock, run.config)
    else:  # the day before the very first purchase has no level yet
        card["plan"] = {"reasons": [f"Every stock starts with a normal place of {run.config['places']['normal']:.0%}."], "what_proves_it_wrong_in_words": "The level is set at the first purchase."}
    for item in cards:
        item.pop("row")
    account, capital = run.result.equity.iloc[-1], run.config["places"]["start_capital"]
    return {"date": day, "period": period, "decided": decided, "stock": stock, "moves": moves, "headline": headline(cards), "cards": cards,
            "candles": candles(run.data, stock, known), "level_path": level_path(run, stock, known), "fills": fill_marks(run.result.fills, stock, known),
            "record": record_of(day, stock) if with_record else None, "can_reveal": day < pd.Timestamp(PERIODS[period][1]),
            "account": {"equity": account["equity"], "cash": account["cash"], "return": account["equity"] / capital - 1,
                        "invested": 1 - account["cash"] / account["equity"], "start": run.result.equity.index[0]}}


@lru_cache(24)
def cases_until(day):
    return xray.past_cases(config_for("v4"), RAW, day)


def record_of(day, stock):
    """How similar weeks had ended, as it was known on that day. Not available before 2016."""
    if day < CASES_START:
        return None
    run = replay(find_period(day), day)
    look = tuple(table[stock].iloc[-1] for table in xray.looks(run.data, run.signals))
    return record_view(xray.track_record(cases_until(day), stock, look))


def reveal(date, stock):
    """What happened after that day: the price, the Nifty, and what V4 did. This is the only answer that reads later prices."""
    day, _ = move_to(date)
    period = find_period(day)
    run = replay(period, pd.Timestamp(PERIODS[period][1]))
    if stock not in run.data.close.columns:
        raise NotFound(f"{stock!r} is not one of the ten stocks.")
    days, at = run.data.days, run.data.days.get_loc(day)
    until = days[min(len(days) - 1, at + QUARTER)]
    closes, nifty = run.data.close[stock].ffill(), run.data.nifty["close"].ffill()

    def change(series, sessions):
        return series.iloc[at + sessions] / series.iloc[at] - 1 if at + sessions < len(days) else None
    results = [{"name": name, "stock": change(closes, sessions), "nifty": change(nifty, sessions)} for name, sessions in xray.AHEAD.items()]
    fills = saved_fills(period, stock)
    fills = fills[(fills["date"] > day) & (fills["date"] <= until)]
    return {"stock": stock, "candles": candles(run.data, stock, day, until), "until": until, "results": results,
            "level_path": level_path(run, stock, day), "fills": fill_marks(fills, stock, day), "story": story(run, stock, at, results, fills, replay(period, day).result.holdings[stock].broken)}


def saved_fills(period, stock):
    fills = read_run(next(name for name, item in SITE["runs"].items() if item["version"] == "v4" and item["period"] == period))[2]
    return fills[fills["stock"] == stock]


def story(run, stock, at, results, fills, was_broken):
    """Plain sentences about what happened next. For a fall, they say what went wrong."""
    lines = []
    last = next((row for row in reversed(results) if row["stock"] is not None), None)  # three months, or one near the end
    lost = last is not None and last["stock"] < 0
    if last:
        both = f"the stock moved {minus(f'{last['stock']:+.1%}')} and the Nifty {minus(f'{last['nifty']:+.1%}')}"
        with_market = last["nifty"] * last["stock"] > 0 and abs(last["nifty"]) >= abs(last["stock"]) / 2
        lines.append(f"In the next {last['name'].removeprefix('one ')} {both}. " + ("Most of it was the whole market." if with_market else "Most of it was the stock itself."))
    broken = fills[fills["reason"] == "level broken, half sold"]
    if broken.empty and was_broken:
        lines.append("Its level was already broken before this day, so only half was held during this time.")
    elif broken.empty:
        lines.append("The level was not touched in the next three months, so nothing was sold because of it.")
    for _, fill in broken.iterrows():
        lines.append(after_sale(run, stock, fill)["sentence"])
    lines.append("The rules did what they say. They do not know what comes next." if lost else "One good result is not a proof. Look at the track record before you trust it.")
    return {"lost": lost, "main": last, "lines": lines}


def after_sale(run, stock, fill):
    """Did selling half at the level help? Compares the sale price with the price 60 sessions later."""
    days = run.data.days
    at = days.get_loc(fill["date"])
    later = days[min(len(days) - 1, at + QUARTER)]
    change = run.data.close[stock].ffill().at[later] / fill["price"] - 1
    helped = change < 0
    return {"date": fill["date"], "price": fill["price"], "later": later, "change": change, "helped": helped,
            "sentence": f"On {fill['date'].day} {fill['date']:%b %Y} the level was touched and half was sold at ₹{fill['price']:,.2f}. "
                        f"By {later.day} {later:%b %Y} the price was {abs(change):.1%} {'lower, so the sale helped' if helped else 'higher, so the sale cost money'}."}


def one_fill(name, number):
    """One buy or sale with the prices around it. A half sale also says if it helped."""
    if name not in SITE["runs"] or SITE["runs"][name]["version"] != "v4" or number not in read_run(name)[2].index:
        raise NotFound("There is no such buy or sale.")
    period, fill = SITE["runs"][name]["period"], read_run(name)[2].loc[number]
    run, stock = replay(period, pd.Timestamp(PERIODS[period][1])), fill["stock"]
    days, at = run.data.days, run.data.days.get_loc(fill["date"])
    first, last = days[max(0, at - QUARTER)], days[min(len(days) - 1, at + QUARTER)]
    path = [point for point in level_path(run, stock, first) if point[0] <= last]
    marks = [mark for mark in fill_marks(saved_fills(period, stock), stock, first) if mark["date"] <= last]
    return {"company": SITE["stock_names"][stock], **{key: fill[key] for key in ("stock", "date", "side", "shares", "price", "reason")},
            "value": fill["shares"] * fill["price"], "costs": fill["fees"] + fill["slippage"], "candles": candles(run.data, stock, first, last),
            "level_path": path, "fills": marks, "after": after_sale(run, stock, fill) if fill["reason"] == "level broken, half sold" else None}


@lru_cache(1)
def moments():
    """Shortcuts: two famous days, and the half sales that cost and saved the most, found in the saved list."""
    found = []
    for name, item in SITE["runs"].items():
        if item["version"] == "v4":
            run = replay(item["period"], pd.Timestamp(PERIODS[item["period"]][1]))
            fills = read_run(name)[2]
            for _, fill in fills[fills["reason"] == "level broken, half sold"].iterrows():
                days, result = run.data.days, after_sale(run, fill["stock"], fill)
                if days.get_loc(fill["date"]) + QUARTER < len(days):
                    found.append({"date": days[days.get_loc(fill["date"]) - 1], "stock": fill["stock"], "change": result["change"]})
    worst, best = max(found, key=lambda item: item["change"]), min(found, key=lambda item: item["change"])
    famous = [{key: item[key] for key in ("name", "date", "stock")} for item in SITE["moments"] if item["group"] == "original"]
    return famous + [{"name": "Half sale that cost the most", **worst}, {"name": "Half sale that helped the most", **best}]
