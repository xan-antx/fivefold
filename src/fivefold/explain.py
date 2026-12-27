"""Plain-English cards and explanations, built from templates and real numbers. No AI is called."""
import pandas as pd

from .costs import buy_price
from .risk import position_size


def votes_text(signals, active, day, stock):
    votes = [int(signals.factors[name].vote.at[day, stock]) for name in active]
    return (f"{votes.count(1)} of {len(votes)} votes in favour, {votes.count(-1)} against "
            f"(score {signals.score.at[day, stock]:+.2f}).")


def factor_rows(signals, active, day, stock):
    """One row per factor: name, vote and reason."""
    return [{"factor": signals.factors[name].name, "vote": int(signals.factors[name].vote.at[day, stock]),
             "reason": signals.factors[name].reason(day, stock), "counted": name in active}
            for name in signals.factors]


def make_card(data, signals, result, config, day, stock):
    """Everything a person needs to act on one stock at the next open."""
    active, risk = config["factors"]["active"], config["risk"]
    decisions = result.decisions
    row = decisions[(decisions["date"] == day) & (decisions["stock"] == stock)].iloc[0]
    close, atr = data.close[stock].ffill().at[day], signals.atr.at[day, stock]
    card = {"stock": stock, "date": day, "action": row["action"], "close": float(close),
            "entry": None, "stop": None, "target": None, "shares": None,
            "votes": factor_rows(signals, active, day, stock)}

    if row["action"] == "BUY":
        account = result.equity.loc[:day].iloc[-1] if len(result.equity.loc[:day]) else None
        equity = account["equity"] if account is not None else risk["start_capital"]
        buy_month = (day + pd.offsets.BDay(1)).to_period("M")  # the tight stop ends with the month
        month = result.events[(result.events["event"] == "month target hit")
                              & (result.events["date"].dt.to_period("M") == buy_month)]
        width = risk["tight_stop_atr"] if len(month) else risk["stop_atr"]
        entry = buy_price(close, config["costs"])  # the real entry is the next open; this is our best guess
        stop = entry - width * atr
        # Cash is checked at the open, after the day's sales, so here we show the size before that check.
        card.update(entry=entry, stop=stop, target=entry + 2 * (entry - stop),
                    shares=position_size(equity, entry, atr, equity, config))
    elif stock in result.positions and row["action"] in ("HOLD", "SELL"):
        p = result.positions[stock]
        card.update(entry=p.entry_price, stop=p.stop, shares=p.shares,
                    target=p.entry_price + 2 * (p.entry_price - p.first_stop))
    card["why"] = why(row, votes_text(signals, active, day, stock), signals, config, day, stock)
    return card


def why(row, votes, signals, config, day, stock):
    score, own, rules = signals.score.at[day, stock], signals.own.at[day, stock], config["decision"]
    action = row["action"]
    if action == "BUY":
        return f"{votes} The score is at least {rules['buy_score']:+.1f} and the stock's own votes agree."
    if action == "SELL":
        if score <= rules["sell_score"]:
            return f"{votes} The score fell to {rules['sell_score']:+.1f} or lower, so we leave at the next open."
        return f"{votes} The whole account is paused after a large fall, so everything is sold."
    if action == "HOLD":
        return f"{votes} That is above the sell level of {rules['sell_score']:+.1f}, so we keep it. The stop protects us."
    if row["note"]:
        return f"{votes} The votes say buy, but a limit blocks it: {row['note']}."
    if score >= rules["buy_score"] and own < rules["min_own_votes"]:
        return f"{votes} The market is calm, but the stock's own three votes do not support a buy."
    return f"{votes} That is below the buy level of {rules['buy_score']:+.1f}."


def what_went_wrong(trade, signals, active, data):
    """For a losing trade: were the rules followed, how big was the loss, and which factors had doubts?"""
    lines = []
    actual, planned = -trade["profit"], trade["planned_loss"]
    exits = {"stop": "the stop was hit", "sell signal": "the score fell to the sell level",
             "account pause": "the whole account was paused", "open at end": "the period ended"}
    lines.append(f"Rules followed: yes. The order was given after the close on {trade['signal_date']:%d %b %Y}, "
                 f"filled at the next open, and closed because {exits[trade['exit_reason']]}.")
    lines.append(f"Planned loss at the first stop: ₹{planned:,.0f}. Actual loss with costs: ₹{actual:,.0f} "
                 f"({actual / trade['equity_at_entry']:.2%} of the account).")
    if trade["exit_reason"] == "stop":
        day_open = data.open.at[trade["exit_date"], trade["stock"]]
        if day_open < trade["last_stop"]:
            lines.append(f"The stock opened at ₹{day_open:,.2f}, already below the stop of ₹{trade['last_stop']:,.2f}. "
                         "An overnight gap like this cannot be avoided with a stop.")
    doubts = [f"{signals.factors[name].name} ({signals.factors[name].vote.at[trade['signal_date'], trade['stock']]:+d})"
              for name in active if signals.factors[name].vote.at[trade["signal_date"], trade["stock"]] <= 0]
    lines.append("Factors that did not support the buy: " + (", ".join(doubts) if doubts else "none, all agreed") + ".")
    return lines


def card_text(card):
    """A short version of a card for a text message."""
    lines = [f"{card['stock']}: {card['action']}"]
    if card["entry"] is not None:
        lines.append(f"Entry {card['entry']:,.2f} | Stop {card['stop']:,.2f} | Target {card['target']:,.2f} "
                     f"| {card['shares']} shares")
    return "\n".join(lines + [card["why"]])
