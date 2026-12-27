"""The Fivefold dashboard. Start it with: python run.py app"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from fivefold import charts  # noqa: E402
from fivefold.config import LIVE, RAW, RESULTS, ROOT, changed, load_config  # noqa: E402
from fivefold.data import load_dataset  # noqa: E402
from fivefold.explain import make_card, what_went_wrong  # noqa: E402
from fivefold.metrics import drawdown, period_returns  # noqa: E402
from fivefold.pipeline import load_json, run_period  # noqa: E402

st.set_page_config(page_title="Fivefold", layout="wide")
CONFIG = load_config(ROOT / "config_frozen.yaml")
PERIODS = {name: [pd.Timestamp(d) for d in CONFIG["periods"][name]] for name in ("development", "validation", "unseen")}
LABELS = {"development": "Development 2016-2021 (used to build the rules)",
          "validation": "Validation 2022-2023 (checked once)",
          "unseen": "Unseen 2024-2026 (run once, after the freeze)"}
COLORS = {"BUY": "green", "HOLD": "blue", "SELL": "red", "STAY OUT": "gray"}


@st.cache_resource(max_entries=20, show_spinner="Reading the data and replaying the rules...")
def run_until(start, day, folder):
    """Replays the strategy using only data up to `day`. Nothing later is loaded."""
    return run_period(CONFIG, start, day, load_dataset(day, folder))


@st.cache_resource(max_entries=30, show_spinner="Running the experiment...")
def experiment(active, thresholds):
    config = changed(CONFIG, "factors", active=list(active))
    config = changed(config, "decision", buy_score=thresholds[0], sell_score=thresholds[1])
    config = changed(config, "risk", stop_atr=thresholds[2])
    return run_period(config, *config["periods"]["proofs"])


@st.cache_data
def saved_table(period, name):
    dates = {"curves": ["date"], "trades": ["signal_date", "entry_date", "exit_date"]}[name]
    return pd.read_csv(RESULTS / period / f"{name}.csv", parse_dates=dates)


def money(value):
    return f"{'-' if value < 0 else ''}₹{abs(value):,.0f}"


def percent(value):
    return "n/a" if value is None else f"{value:+.1%}"


# Tab 1 ---------------------------------------------------------------------------------------
def show_card(card):
    with st.container(border=True):
        left, right = st.columns([3, 2])
        left.markdown(f"### {card['stock']}")
        right.markdown(f"### :{COLORS[card['action']]}[{card['action']}]")
        if card["entry"] is None:
            st.caption(f"Last close ₹{card['close']:,.2f}")
        else:
            cells = st.columns(4)
            label = "Entry (about)" if card["action"] == "BUY" else "Bought at"
            for cell, (name, value) in zip(cells, [
                    (label, f"₹{card['entry']:,.2f}"), ("Stop", f"₹{card['stop']:,.2f}"),
                    ("Target", f"₹{card['target']:,.2f}"), ("Shares", f"{card['shares']:,}")]):
                cell.markdown(f"<small>{name}</small><br><b>{value}</b>", unsafe_allow_html=True)
        st.write(card["why"])
        with st.expander("The five votes"):
            for row in card["votes"]:
                st.markdown(f"**{row['vote']:+d}** · {row['reason']}" if row["vote"] else f"**0** · {row['reason']}")


def show_future(run, card, period, folder):
    """After "Reveal": what happened to this stock after the decision."""
    day, stock = card["date"], card["stock"]
    end = PERIODS[period][1]
    full = run_until(PERIODS[period][0], end, folder)
    st.plotly_chart(charts.price_path(full.data, stock, day, card), width="stretch")
    trades = full.result.trades
    match = trades[(trades["stock"] == stock) & (trades["signal_date"] <= day) & (trades["exit_date"] > day)]
    if match.empty:
        st.info("The strategy had no trade in this stock on that day.")
        return
    trade = match.iloc[0]
    st.write(f"Bought {trade['shares']:,} shares on {trade['entry_date']:%d %b %Y} at ₹{trade['entry_price']:,.2f}. "
             f"Left on {trade['exit_date']:%d %b %Y} at ₹{trade['exit_price']:,.2f} ({trade['exit_reason']}). "
             f"Profit after costs: **{money(trade['profit'])}** ({trade['return']:+.1%}).")
    if trade["profit"] < 0:
        with st.expander("What went wrong?", expanded=True):
            for line in what_went_wrong(trade, full.signals, full.data, CONFIG):
                st.write("- " + line)


def decision_tab():
    live = (LIVE / "manifest.json").exists()
    source = st.radio("Data", ["Saved history", "Latest live data"], horizontal=True) if live else "Saved history"
    folder = RAW if source == "Saved history" else LIVE
    end = PERIODS["unseen"][1] if folder == RAW else pd.Timestamp(load_json(LIVE / "manifest.json")["end"])
    left, right = st.columns([1, 2])
    chosen = left.date_input("Decide after the close of", value=end, min_value=PERIODS["development"][0], max_value=end)
    right.info("The cards use only data up to this date. Orders are for the next open. "
               "Prices are adjusted for splits and dividends, so old prices look lower than they did then.")
    period = next(name for name, (_, last) in PERIODS.items() if pd.Timestamp(chosen) <= last or name == "unseen")
    run = run_until(PERIODS[period][0], pd.Timestamp(chosen), folder)
    day = run.data.days[-1]
    if day != pd.Timestamp(chosen):
        st.caption(f"The market was closed on that day. Showing {day:%d %b %Y}.")
    account = run.result.equity.iloc[-1]
    st.markdown(f"**After the close of {day:%A, %d %B %Y}** · model account {money(account['equity'])} · "
                f"cash {money(account['cash'])} · {int(account['positions'])} stocks held · period: {LABELS[period]}")

    cards = [make_card(run.data, run.signals, run.result, CONFIG, day, stock) for stock in CONFIG["universe"]]
    cards.sort(key=lambda card: list(COLORS).index(card["action"]))
    columns = st.columns(2)
    for n, card in enumerate(cards):
        with columns[n % 2]:
            show_card(card)

    st.subheader("What happened next?")
    if folder == LIVE or day == PERIODS[period][1]:
        st.write("This is the last day of the period, so there is no future to show.")
        return
    stock = st.selectbox("Stock", [card["stock"] for card in cards])
    if st.toggle("Reveal", key=f"reveal-{day}"):  # a new date starts hidden again
        show_future(run, next(card for card in cards if card["stock"] == stock), period, folder)
    else:
        st.caption("The future is hidden. It has not been loaded.")


# Tab 2 ---------------------------------------------------------------------------------------
def comparison_table(metrics):
    names = {"strategy": "Fivefold", "buy_and_hold": "Same 10 stocks, held", "nifty": "Nifty 50"}
    rows = {names[who]: {"Total return": percent(m["total_return"]), "Yearly return": percent(m["yearly_return"]),
                         "Maximum drawdown": f"-{m['max_drawdown']:.1%}", "Calmar ratio": f"{m['calmar']:.2f}",
                         "Months at +1.5% or more": f"{m['months_target_hit']} of {m['months']}",
                         "Years at +18% or more": f"{m['years_target_hit']} of {m['years']}"}
            for who, m in metrics.items() if who in names}
    return pd.DataFrame(rows).T


def backtest_tab():
    ready = [name for name in PERIODS if (RESULTS / name / "metrics.json").exists()]
    period = st.radio("Period", ready, format_func=LABELS.get, horizontal=True)
    metrics = load_json(RESULTS / period / "metrics.json")
    curves, trades = saved_table(period, "curves").set_index("date"), saved_table(period, "trades")
    capital, risk, m = CONFIG["risk"]["start_capital"], CONFIG["risk"], metrics["strategy"]
    st.table(comparison_table(metrics))
    st.caption("Maximum drawdown is the largest fall from a peak. Calmar is yearly return divided by maximum "
               "drawdown. These two were chosen as the main measures in advance.")
    cells = st.columns(5)
    cells[0].metric("Trades", m["trades"])
    cells[1].metric("Win rate", f"{m['win_rate']:.0%}")
    cells[2].metric("Fees", money(m["fees"]))
    cells[3].metric("Slippage", money(m["slippage"]))
    cells[4].metric("Money invested, average", f"{m['average_invested']:.0%}")

    st.plotly_chart(charts.lines(curves, "Growth of ₹10,00,000"), width="stretch")
    falls = curves.apply(lambda curve: drawdown(curve, capital))
    st.plotly_chart(charts.lines(falls, "Drawdown: how far below the peak", ".0%"), width="stretch")
    months = period_returns(curves["strategy"], capital, "ME")
    years = period_returns(curves, capital, "YE")
    st.plotly_chart(charts.return_bars(months, "Profit or loss by month", risk["month_target"],
                                       risk["month_loss_limit"]), width="stretch")
    left, right = st.columns(2)
    left.plotly_chart(charts.return_bars(years["strategy"], "Profit or loss by year", risk["year_target"],
                                         date_format="%Y"), width="stretch")
    table = years.map("{:+.1%}".format)
    table.index = table.index.year.astype(str)
    right.write("Every year next to the comparisons")
    right.table(table.rename(columns={name: label for name, (label, _) in charts.CURVES.items()}))
    st.subheader("Trade log")
    numbers = trades.select_dtypes("number").round(4)
    dates = {name: trades[name].dt.strftime("%Y-%m-%d") for name in ("signal_date", "entry_date", "exit_date")}
    st.dataframe(trades.assign(**numbers, **dates), hide_index=True, width="stretch")


# Tab 3 ---------------------------------------------------------------------------------------
def lab_tab():
    st.warning("Experiment. This uses 2016-2023 only and never changes the frozen strategy. "
               "Picking the best-looking setting here would be fitting to the past.")
    names = {"trend": "Trend", "strength": "Relative strength", "delivery": "Delivery", "fear": "Fear", "panic": "Crowd Panic"}
    with st.form("lab"):
        active = st.multiselect("Factors that vote", list(names), default=list(names), format_func=names.get)
        cells = st.columns(3)
        buy = cells[0].slider("Buy when the score is at least", 0.0, 1.0, CONFIG["decision"]["buy_score"], 0.05)
        sell = cells[1].slider("Sell when the score is at most", -1.0, 0.2, CONFIG["decision"]["sell_score"], 0.05)
        stop = cells[2].slider("Stop distance, in ATRs", 1.0, 6.0, CONFIG["risk"]["stop_atr"], 0.5)
        st.form_submit_button("Run experiment")
    if not set(active) & {"trend", "strength", "delivery"}:
        st.error("Keep at least one of Trend, Relative strength or Delivery. Without them no stock can be bought.")
        return
    rules = CONFIG["decision"]
    normal = experiment(tuple(names), (rules["buy_score"], rules["sell_score"], CONFIG["risk"]["stop_atr"]))
    test = experiment(tuple(sorted(active, key=list(names).index)), (round(buy, 2), round(sell, 2), stop))
    rows = {}
    for label, run in (("Frozen rules", normal), ("Experiment", test)):
        m = run.metrics["strategy"]
        rows[label] = {"Total return": percent(m["total_return"]), "Maximum drawdown": f"-{m['max_drawdown']:.1%}",
                       "Calmar ratio": "n/a" if m["calmar"] is None else f"{m['calmar']:.2f}", "Trades": m["trades"]}
    st.table(pd.DataFrame(rows).T)
    curves = pd.DataFrame({"strategy": normal.curves["strategy"], "buy_and_hold": test.curves["strategy"]})
    figure = charts.lines(curves, "Growth of ₹10,00,000, 2016-2023")
    figure.data[0].name, figure.data[1].name = "Frozen rules", "Experiment"
    st.plotly_chart(figure, width="stretch")


# Tab 4 ---------------------------------------------------------------------------------------
def verdict(passed, text):
    (st.success if passed else st.error)(("✔ " if passed else "✘ ") + text)


def result_table(rows, first_column):
    """The same readable columns for every table of backtest runs."""
    return pd.DataFrame([{first_column: row[first_column], "total return": percent(row["total_return"]),
                          "maximum drawdown": f"-{row['max_drawdown']:.1%}", "calmar": f"{row['calmar']:.2f}",
                          "trades": row["trades"], "win rate": f"{row['win_rate']:.0%}"} for row in rows])


def proof_tab():
    proofs = load_json(RESULTS / "proofs.json")
    st.write("All six proofs use 2016-2023 only.")

    st.subheader("1. Factor removal: does each factor help?")
    rows = proofs["factor_removal"]
    helped = [r["removed"] for r in rows[1:] if r["helped_calmar"]]
    verdict(len(helped) == 5, f"{len(helped)} of 5 factors improved the Calmar ratio: {', '.join(helped) or 'none'}.")
    st.table(result_table(rows, "removed"))

    st.subheader("2. Leak test: can it see the future?")
    leak = proofs["leak_test"]
    verdict(leak["passed"], f"Data was cut, and separately scrambled, after {len(leak['dates'])} random dates. "
            + ("No earlier decision changed." if leak["passed"] else "Some earlier decisions changed."))

    st.subheader("3. Luck test: is it better than random trading?")
    luck = proofs["luck_test"]
    rank = luck["percentile"]
    verdict(rank["calmar"] >= 0.95, f"Fivefold beat {rank['calmar']:.1%} of {luck['strategies']:,} random strategies on "
            f"Calmar, {rank['total_return']:.1%} on return and {rank['max_drawdown']:.1%} on drawdown. "
            "We ask for 95% on Calmar before calling it skill.")
    st.plotly_chart(charts.luck_histogram(luck["random_returns"], luck["ours"]["total_return"]), width="stretch")

    st.subheader("4. Cost stress: does it survive higher costs and late trades?")
    stress = proofs["cost_stress"]
    verdict(all(r["total_return"] > 0 for r in stress), "Return in every case: "
            + ", ".join(f"{r['case']} {r['total_return']:+.1%}" for r in stress) + ".")
    st.table(result_table(stress, "case"))

    st.subheader("5. Refused trades: what did the limits block?")
    refused = {r["group"]: r for r in proofs["refused_trades"]["rows"]}
    taken, blocked = refused["taken by the strategy, same exit rules"], refused["all refused"]
    better = [name for name, row in refused.items() if name.startswith("refused: ")
              and row["average_return"] > taken["average_return"]]
    verdict(not better, f"Blocked trades would have made {blocked['average_return']:+.2%} on average, against "
            f"{taken['average_return']:+.2%} for the trades taken. Blocked groups that would have done better: "
            f"{', '.join(name.removeprefix('refused: ') for name in better) or 'none'}.")
    st.table(pd.DataFrame(proofs["refused_trades"]["rows"]).assign(
        average_return=lambda t: t["average_return"].map("{:+.2%}".format), win_rate=lambda t: t["win_rate"].map("{:.0%}".format)))

    st.subheader("6. Data and trade-log checks")
    checks = proofs["checks"]
    verdict(checks["passed"], f"The trade log rebuilds the final equity to within ₹{checks['equity_gap_rupees']:.4f}.")
    st.table(pd.DataFrame(checks["trade_log"]))
    remarks = [row for row in checks["data"] if row["status"] != "pass"]
    st.write(f"{len(checks['data']) - len(remarks)} of {len(checks['data'])} data checks passed without remarks. The rest:")
    st.dataframe(pd.DataFrame(remarks), hide_index=True, width="stretch")


st.title("Fivefold")
st.caption("Five votes on ten large NSE stocks, once a day after the close. A learning project, not investment advice.")
for tab, content in zip(st.tabs(["Decision", "Backtest", "Factor Lab", "Proof"]),
                        [decision_tab, backtest_tab, lab_tab, proof_tab]):
    with tab:
        content()
