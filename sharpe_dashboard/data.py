"""Daily closing prices, one column per stock."""

from collections.abc import Sequence
from datetime import date, timedelta

import numpy as np
import pandas as pd

DEFAULT_STOCKS = ("INFY", "ITC", "HDFCBANK", "HINDUNILVR", "RELIANCE")
HISTORY_START = date(2015, 1, 1)
MAX_STOCKS = 8  # one colour each


class DataError(ValueError):
    """The requested prices are missing or too short to use."""


def download(
    stocks: Sequence[str] = DEFAULT_STOCKS,
    start: date | None = None,
    end: date | None = None,
) -> pd.DataFrame:
    """Yahoo Finance prices, adjusted for splits and dividends. `end` is inclusive.

    A name without a suffix, such as INFY, means the National Stock Exchange (INFY.NS).
    `end` defaults to yesterday, because today's bar keeps changing until the market closes.
    """
    import yfinance as yf

    names = list(dict.fromkeys(s.strip().upper().removesuffix(".NS") for s in stocks if s.strip()))
    if not 2 <= len(names) <= MAX_STOCKS:
        raise DataError(f"Pick between 2 and {MAX_STOCKS} different stocks.")
    tickers = [name if "." in name else f"{name}.NS" for name in names]
    start = start or HISTORY_START
    end = end or date.today() - timedelta(days=1)
    try:
        raw = yf.download(
            tickers,
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),  # Yahoo treats `end` as exclusive
            auto_adjust=True,
            progress=False,
            threads=False,  # parallel downloads can fail with "database is locked"
        )
    except Exception as exc:
        raise DataError(f"Yahoo Finance request failed: {exc}") from exc
    if raw is None or raw.empty:
        raise DataError(
            "Yahoo Finance returned no prices. Check the names and dates, or try again later: "
            "it limits how often one address can ask."
        )
    close = raw["Close"]
    missing = [
        name
        for name, ticker in zip(names, tickers, strict=True)
        if ticker not in close.columns or close[ticker].isna().all()
    ]
    if missing:
        raise DataError(f"No prices for: {', '.join(missing)}")
    # Keep only days when every stock has a price, so all are judged on the same days.
    prices = close[tickers].set_axis(names, axis=1).dropna()
    if (prices <= 0).any(axis=None):
        raise DataError("Prices must be positive.")
    return prices


def demo_prices(days: int = 1500, seed: int = 11) -> pd.DataFrame:
    """Simulated stocks for tests and offline use. They share a market but differ in risk."""
    rng = np.random.default_rng(seed)
    market = rng.normal(0, 0.008, days)
    paths = {
        name: 100 * np.exp(np.cumsum(drift + market + rng.normal(0, noise, days)))
        for name, drift, noise in (
            ("ROCKET", 0.0010, 0.024),
            ("STEADY", 0.0009, 0.005),
            ("MIDDLE", 0.0002, 0.012),
            ("SLEEPY", 0.0002, 0.004),
            ("FADING", -0.0002, 0.015),
        )
    }
    return pd.DataFrame(paths, index=pd.bdate_range("2020-01-01", periods=days, name="Date"))
