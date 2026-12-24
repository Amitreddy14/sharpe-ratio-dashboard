"""Web app: `uv run streamlit run streamlit_app.py`."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from sharpe_dashboard.chart import (
    BAR_PANELS,
    drawdown_lines,
    growth_lines,
    score_bars,
    stock_colors,
)
from sharpe_dashboard.data import (
    DEFAULT_STOCKS,
    HISTORY_START,
    MAX_STOCKS,
    DataError,
    demo_prices,
    download,
)
from sharpe_dashboard.metrics import DEFAULT_RISK_FREE
from sharpe_dashboard.periods import EXAMPLE, years_back
from sharpe_dashboard.ranking import (
    explain,
    headline,
    places,
    rolling_winners,
    scorecard,
    top_earner,
)

CHOICES = [
    *DEFAULT_STOCKS,
    "TCS",
    "ICICIBANK",
    "SBIN",
    "AXISBANK",
    "KOTAKBANK",
    "BHARTIARTL",
    "LT",
    "MARUTI",
    "M&M",
    "SUNPHARMA",
    "TITAN",
    "ASIANPAINT",
    "NTPC",
    "ULTRACEMCO",
    "BAJFINANCE",
]
NO_TOOLBAR = {"displayModeBar": False}  # on phones it covers the chart titles
PERIODS = ["Example: Apr 2020 to Dec 2022", "Last 5 years", "Last 3 years", "Choose dates"]


@st.cache_data(ttl="6h", max_entries=100, show_spinner="Fetching prices from Yahoo Finance...")
def yahoo_prices(stocks: tuple[str, ...], end: date) -> pd.DataFrame:
    return download(stocks, end=end)


@st.cache_data(max_entries=100, show_spinner="Checking other periods...")
def other_periods(prices: pd.DataFrame, days: int, risk_free: float) -> pd.DataFrame:
    return rolling_winners(prices, days, risk_free)


st.set_page_config(page_title="Sharpe Ratio Dashboard", page_icon="📊", layout="wide")
st.title("Sharpe Ratio Dashboard")
st.write("The stock that returned the most isn't always the one worth holding. Risk decides that.")

yesterday = date.today() - timedelta(days=1)
with st.sidebar:
    live = st.radio("Prices", ["Yahoo Finance", "Simulated stocks"]) == "Yahoo Finance"
    start, end = date.min, date.max
    if live:
        stocks = st.multiselect(
            "Stocks",
            CHOICES,
            default=list(DEFAULT_STOCKS),
            max_selections=MAX_STOCKS,
            accept_new_options=True,
            help="Type any other NSE symbol to add it.",
        )
        period = st.radio("Period", PERIODS)
        if period == PERIODS[0]:
            start, end = EXAMPLE
        elif period == PERIODS[3]:
            start = st.date_input("From", EXAMPLE[0], min_value=HISTORY_START, max_value=yesterday)
            end = st.date_input("To", yesterday, min_value=HISTORY_START, max_value=yesterday)
        else:
            start, end = years_back(yesterday, 5 if period == PERIODS[1] else 3), yesterday
    else:
        st.caption("Made-up prices that work without the internet.")
    risk_free = (
        st.slider(
            "Risk-free rate (% a year)",
            0.0,
            10.0,
            DEFAULT_RISK_FREE * 100,
            0.25,
            help="What you could earn without risk. Sharpe and Sortino count only the return "
            "above it.",
        )
        / 100
    )

try:
    history = yahoo_prices(tuple(stocks), yesterday) if live else demo_prices()
    prices = history.loc[str(start) : str(end)] if live else history
    card = scorecard(prices, risk_free)
except DataError as exc:
    st.error(str(exc))
    if live:
        st.info("The simulated stocks in the sidebar work without Yahoo Finance.")
    st.stop()

first, earner = str(card.index[0]), top_earner(card)
st.subheader(headline(card))
st.caption(f"{prices.index[0]:%d %b %Y} to {prices.index[-1]:%d %b %Y}, {len(prices):,} days")
if live and (prices.index[0].date() - start).days > 10:
    st.warning("The period starts later than you asked, because one stock has no earlier prices.")

if first != earner:
    for column, stock in zip(st.columns(2), (earner, first), strict=True):
        row = card.loc[stock]
        column.markdown(
            f"**{stock}**, rank {row['Rank']:.0f}  \n"
            f"Returned {row['Total return']:.0%} and fell {-row['Max drawdown']:.0%} at worst. "
            f"Sharpe {row['Sharpe']:.2f}, Sortino {row['Sortino']:.2f}."
        )
    st.write(explain(card))

table = card[["Rank", "Total return", "Sharpe", "Sortino", "Max drawdown", "Average place"]]
st.dataframe(
    table.style.format(
        {
            "Total return": "{:.0%}",
            "Sharpe": "{:.2f}",
            "Sortino": "{:.2f}",
            "Max drawdown": "{:.0%}",
            "Average place": "{:.2f}",
        }
    )
)
st.caption(
    "Average place is the mean of a stock's places on Sharpe, Sortino and max drawdown. The lowest "
    "ranks first, and a higher Sharpe breaks a tie."
)
if (card["Sharpe"] < 0).any():
    st.info(
        "A negative Sharpe means the stock earned less than the risk-free rate. Do not compare two "
        "negative ones: more volatility brings the number closer to zero, which looks better but "
        "is not."
    )

colors = stock_colors([str(c) for c in prices.columns])
for pair in (BAR_PANELS[:2], BAR_PANELS[2:]):
    for column, name in zip(st.columns(2), pair, strict=True):
        column.plotly_chart(score_bars(card, name, colors), theme=None, config=NO_TOOLBAR)
st.plotly_chart(growth_lines(prices, colors), theme=None, config=NO_TOOLBAR)
st.plotly_chart(drawdown_lines(prices, card, colors), theme=None, config=NO_TOOLBAR)

if live:
    st.subheader("Is this period typical?")
    windows = other_periods(history, len(prices), risk_free)
    if len(windows) < 12:
        st.write("This period is too long to compare with others since 2015. Try a shorter one.")
    else:
        differ = (windows["Returned most"] != windows["Ranked first"]).mean()
        st.write(
            f"The same ranking on {len(windows)} periods of this length, one starting each month "
            f"since {windows['From'].iloc[0]:%B %Y}: the top earner did **not** rank first in "
            f"**{differ:.0%}** of them. The periods overlap, so they are not independent."
        )
        counts = pd.DataFrame(
            {
                name: windows[name].value_counts(normalize=True)
                for name in ("Returned most", "Ranked first")
            }
        )
        st.dataframe(counts.reindex(card.index).fillna(0).style.format("{:.0%}"))

with st.expander("How to read the scores", expanded=True):
    st.markdown(
        """
| Score | Question it answers | Think of a road trip |
|---|---|---|
| **Sharpe** | How much extra return for each unit of ups and downs? | Distance covered per bump |
| **Sortino** | The same, but only *falls* count as risk | Only potholes count, not speed boosts |
| **Max drawdown** | What was the worst fall from a peak? | The deepest ditch you drove into |

Higher is better for Sharpe and Sortino. A drawdown closer to 0% is better.
        """
    )
with st.expander("Each stock's place on each score"):
    st.dataframe(places(card))
st.caption(
    "Prices include dividends. Past risk does not predict future risk. Not investment advice."
)
