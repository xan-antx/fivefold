"""Turns an equity curve and a trade log into the numbers we report."""
import numpy as np
import pandas as pd


def drawdown(equity, start_capital):
    """How far below its all-time peak the account is each day, as a negative share."""
    peak = equity.cummax().clip(lower=start_capital)
    return equity / peak - 1


def period_returns(equity, start_capital, frequency):
    """Return of each month ("ME") or year ("YE"), measured from the last close before it."""
    ends = equity.resample(frequency).last()
    return ends / ends.shift(1).fillna(start_capital) - 1


def curve_metrics(equity, start_capital):
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    growth = equity.iloc[-1] / start_capital
    yearly = growth ** (1 / years) - 1
    worst = -drawdown(equity, start_capital).min()
    return {
        "final_equity": float(equity.iloc[-1]),
        "total_return": float(growth - 1),
        "yearly_return": float(yearly),
        "max_drawdown": float(worst),
        "calmar": float(yearly / worst) if worst > 0 else None,
    }


def trade_metrics(trades):
    if trades.empty:
        return {"trades": 0}
    closed = trades[trades["exit_reason"] != "open at end"]
    wins, losses = closed[closed["profit"] > 0], closed[closed["profit"] <= 0]
    loss_share = -closed["profit"] / closed["equity_at_entry"]
    return {
        "trades": len(trades),
        "closed_trades": len(closed),
        "win_rate": float(len(wins) / len(closed)) if len(closed) else None,
        "average_win": float(wins["profit"].mean()) if len(wins) else None,
        "average_loss": float(losses["profit"].mean()) if len(losses) else None,
        "median_sessions_held": float(closed["sessions_held"].median()) if len(closed) else None,
        "fees": float((trades["entry_fees"] + trades["exit_fees"]).sum()),
        "slippage": float(trades["slippage"].sum()),
        "worst_loss_share": float(max(0, loss_share.max())) if len(closed) else None,
        "trades_losing_over_1pct": int((loss_share > 0.01).sum()),
        "stops_hit": int((closed["exit_reason"] == "stop").sum()),
    }


def target_metrics(equity, risk):
    """How often the profit targets and loss limits were met."""
    months = period_returns(equity, risk["start_capital"], "ME")
    years = period_returns(equity, risk["start_capital"], "YE")
    return {
        "months": len(months),
        "months_target_hit": int((months >= risk["month_target"]).sum()),
        "months_positive": int((months > 0).sum()),
        "months_below_loss_limit": int((months <= risk["month_loss_limit"]).sum()),
        "worst_month": float(months.min()),
        "best_month": float(months.max()),
        "years": len(years),
        "years_target_hit": int((years >= risk["year_target"]).sum()),
    }


def summarise(result, config):
    risk = config["risk"]
    equity = result.equity["equity"]
    invested = 1 - result.equity["cash"] / equity
    return {
        **curve_metrics(equity, risk["start_capital"]),
        **trade_metrics(result.trades),
        **target_metrics(equity, risk),
        "average_invested": float(np.mean(invested)),
        "refusals": len(result.refusals),
        "pauses": int((result.events["event"] == "paused").sum()),
    }
