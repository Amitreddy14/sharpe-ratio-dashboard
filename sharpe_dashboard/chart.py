"""Plotly charts, and a standalone HTML report made from them."""

from collections.abc import Sequence
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from sharpe_dashboard.metrics import drawdowns
from sharpe_dashboard.ranking import explain, headline, top_earner

INK = "#191919"
MUTED = "#666666"
GRID = "#ececec"
# Ordered so that neighbours stay distinct for colour-blind readers. Do not reshuffle.
PALETTE = (
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
)
PERCENT = {"Total return", "Annual return", "Volatility", "Max drawdown"}
BAR_PANELS = ("Total return", "Sharpe", "Sortino", "Max drawdown")


def stock_colors(stocks: Sequence[str]) -> dict[str, str]:
    """A colour belongs to a stock, not to its rank, so it never changes between charts."""
    return dict(zip(stocks, PALETTE, strict=False))


def score_bars(card: pd.DataFrame, column: str, colors: dict[str, str]) -> go.Figure:
    """One measure for every stock, in overall rank order."""
    values = card[column]
    text = [f"{v:.0%}" if column in PERCENT else f"{v:.2f}" for v in values]
    low, high = min(values.min(), 0.0), max(values.max(), 0.0)
    room = (high - low) * 0.22  # for the numbers beyond the bar ends
    fig = go.Figure(
        go.Bar(
            x=values,
            y=list(card.index),
            orientation="h",
            text=text,
            textposition="outside",
            textfont={"color": INK, "size": 13},
            cliponaxis=False,
            marker={"color": [colors[str(s)] for s in card.index], "cornerradius": 4},
            width=0.6,
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    fig.update_xaxes(
        visible=False,
        range=[low - (room if low < 0 else 0), high + (room if high > 0 else 0)],
        fixedrange=True,
    )
    fig.update_yaxes(
        autorange="reversed", color=INK, automargin=True, ticksuffix="  ", fixedrange=True
    )
    fig.add_vline(x=0, line={"color": MUTED, "width": 1})
    return _style(fig, column, 60 + 34 * len(card), legend=False)


def growth_lines(prices: pd.DataFrame, colors: dict[str, str]) -> go.Figure:
    fig = _lines(prices / prices.iloc[0] * 100, colors, "%{y:.0f}")
    fig.update_yaxes(tickformat=".0f")
    return _style(fig, "Value of ₹100 invested", 420)


def drawdown_lines(prices: pd.DataFrame, card: pd.DataFrame, colors: dict[str, str]) -> go.Figure:
    """The first-ranked stock against the top earner, or the runner-up if they are the same.

    Only two, because these lines cross all the time and more would be unreadable.
    """
    first, earner = str(card.index[0]), top_earner(card)
    pair = [first, earner if earner != first else str(card.index[1])]
    fig = _lines(drawdowns(prices)[pair], colors, "%{y:.1%}")
    fig.update_yaxes(tickformat=".0%")
    return _style(fig, f"Fall from the highest price so far: {pair[0]} and {pair[1]}", 360)


def _lines(frame: pd.DataFrame, colors: dict[str, str], hover: str) -> go.Figure:
    fig = go.Figure()
    for stock in frame.columns:
        fig.add_scatter(
            name=str(stock),
            x=frame.index,
            y=frame[stock],
            mode="lines",
            line={"color": colors[str(stock)], "width": 2},
            hovertemplate=hover,
        )
    fig.update_xaxes(gridcolor=GRID, color=MUTED, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, color=MUTED, zeroline=False, automargin=True)
    return fig


def _style(fig: go.Figure, title: str, height: int, legend: bool = True) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        title={"text": title, "x": 0, "xref": "container", "y": 0.98, "yanchor": "top"},
        title_font={"size": 15, "color": INK},
        font={"family": "Inter, system-ui, sans-serif", "color": INK},
        hovermode="x unified" if legend else "closest",
        showlegend=legend,
        # Below the plot, where it can wrap on a phone without covering the title.
        legend={"orientation": "h", "yanchor": "top", "y": -0.12, "x": 0},
        height=height,
        margin={"l": 8, "r": 8, "t": 40, "b": 8},
    )
    return fig


def write_report(prices: pd.DataFrame, card: pd.DataFrame, path: Path) -> None:
    """All charts in one HTML file that works offline."""
    colors = stock_colors([str(c) for c in prices.columns])
    figures = [score_bars(card, column, colors) for column in BAR_PANELS]
    figures += [growth_lines(prices, colors), drawdown_lines(prices, card, colors)]
    blocks = [
        fig.to_html(full_html=False, include_plotlyjs=i == 0, config={"responsive": True})
        for i, fig in enumerate(figures)
    ]
    bars = "".join(f"<div>{b}</div>" for b in blocks[: len(BAR_PANELS)])
    lines = "".join(blocks[len(BAR_PANELS) :])
    period = f"{prices.index[0]:%d %b %Y} to {prices.index[-1]:%d %b %Y}"
    path.write_text(
        f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>Sharpe Ratio Dashboard</title>
<style>
body {{ font: 16px/1.5 Inter, system-ui, sans-serif; color: {INK}; max-width: 1080px;
        margin: 0 auto; padding: 24px 16px; }}
.bars {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%), 1fr));
         gap: 8px 32px; }}
.bars > div {{ min-width: 0; }}
p {{ color: {MUTED}; }}
</style>
<h1>{escape(headline(card))}</h1>
<p>{period}. Stocks are listed in rank order: the average of their places on Sharpe, Sortino and
max drawdown. {escape(explain(card))}</p>
<div class="bars">{bars}</div>
{lines}
</html>
""",
        encoding="utf-8",
    )
