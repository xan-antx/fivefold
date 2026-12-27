"""Plotly charts for the dashboard. Each function returns one figure."""
import pandas as pd
import plotly.graph_objects as go

BLUE, ORANGE, AQUA, GRAY, RED = "#257de0", "#f47230", "#00b894", "#8a8a8a", "#c62f30"
CURVES = {"strategy": ("Fivefold", BLUE), "buy_and_hold": ("Same 10 stocks, held", ORANGE), "nifty": ("Nifty 50", AQUA)}


def style(figure, title, y_format):
    figure.update_layout(title=title, height=380, margin=dict(l=10, r=10, t=70, b=10), plot_bgcolor="white",
                         paper_bgcolor="white", hovermode="x unified",
                         legend=dict(orientation="h", y=1.02, yanchor="bottom"), bargap=0.25)
    figure.update_xaxes(showgrid=False, linecolor="#d0d0d0")
    figure.update_yaxes(gridcolor="#ececec", tickformat=y_format, zerolinecolor="#b0b0b0")
    return figure


def lines(curves, title, y_format=",.0f"):
    figure = go.Figure()
    for column in curves.columns:
        name, color = CURVES[column]
        figure.add_scatter(x=curves.index, y=curves[column], name=name, mode="lines", line=dict(color=color, width=2))
    return style(figure, title, y_format)


def return_bars(returns, title, target, limit=None, date_format="%b %Y"):
    figure = go.Figure(go.Bar(x=returns.index.strftime(date_format), y=returns, marker_color=BLUE,
                              hovertemplate="%{y:.2%}<extra></extra>"))
    figure.add_hline(y=target, line=dict(color=GRAY, dash="dash", width=1), annotation_text=f"target {target:+.1%}")
    if limit is not None:
        figure.add_hline(y=limit, line=dict(color=RED, dash="dash", width=1), annotation_text=f"limit {limit:+.1%}",
                         annotation_position="bottom right")
    figure = style(figure, title, ".0%")
    return figure.update_layout(showlegend=False)


def price_path(data, stock, day, card, sessions=60):
    """Price around the decision day, with the entry and stop from the card."""
    prices = data.close[stock]
    at = prices.index.get_loc(day)
    window = prices.iloc[max(0, at - sessions):at + sessions + 1]
    figure = go.Figure(go.Scatter(x=window.index, y=window, name=stock, mode="lines", line=dict(color=BLUE, width=2)))
    figure.add_vline(x=day.timestamp() * 1000, line=dict(color=GRAY, dash="dot"), annotation_text="decision day")
    for key, color in (("entry", GRAY), ("stop", RED), ("target", AQUA)):
        if card[key] is not None:
            figure.add_hline(y=card[key], line=dict(color=color, dash="dash", width=1), annotation_text=key,
                             annotation_position="top left")
    return style(figure, f"{stock}: what the price did next", ",.0f").update_layout(showlegend=False)


def luck_histogram(values, ours):
    figure = go.Figure(go.Histogram(x=pd.Series(values), nbinsx=50, marker_color=GRAY,
                                    hovertemplate="%{x}: %{y} random strategies<extra></extra>"))
    figure.add_vline(x=ours, line=dict(color=BLUE, width=3), annotation_text="Fivefold")
    figure = style(figure, "Total return of 1,000 random strategies", ",.0f")
    return figure.update_layout(showlegend=False, hovermode="closest").update_xaxes(tickformat=".0%")
