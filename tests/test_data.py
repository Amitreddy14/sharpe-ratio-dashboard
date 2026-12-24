from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest
import yfinance

from sharpe_dashboard.data import DataError, demo_prices, download


def fake_yahoo(monkeypatch, close: pd.DataFrame) -> dict:
    seen = {}

    def fake_download(tickers, **kwargs):
        seen.update(kwargs, tickers=tickers)
        return pd.concat({"Close": close}, axis=1)

    monkeypatch.setattr(yfinance, "download", fake_download)
    return seen


def closes(days: int = 200) -> pd.DataFrame:
    return demo_prices(days).iloc[:, :2].set_axis(["B.NS", "A.NS"], axis=1)


def test_download_adds_the_exchange_and_keeps_only_shared_days(monkeypatch):
    close = closes()
    close.iloc[3, 0] = np.nan
    seen = fake_yahoo(monkeypatch, close)

    prices = download([" a", "B.NS", "A", ""], date(2020, 1, 1), date(2020, 10, 6))

    assert seen["tickers"] == ["A.NS", "B.NS"]
    assert list(prices.columns) == ["A", "B"]
    assert len(prices) == 199
    assert seen["end"] == "2020-10-07"
    assert seen["auto_adjust"] is True


def test_download_stops_before_todays_unfinished_bar(monkeypatch):
    seen = fake_yahoo(monkeypatch, closes())
    today = date.today()
    download(["A", "B"])
    # `end` is exclusive, so the last day asked for is yesterday
    assert today - timedelta(days=1) <= date.fromisoformat(seen["end"]) <= today


@pytest.mark.parametrize("stocks", [[], ["A", "a.ns"], list("ABCDEFGHI")])
def test_needs_a_sensible_number_of_stocks(stocks):
    with pytest.raises(DataError, match="between 2 and 8"):
        download(stocks)


def test_unusable_prices_are_explained(monkeypatch):
    fake_yahoo(monkeypatch, closes())
    with pytest.raises(DataError, match="No prices for: NOPE"):
        download(["A", "NOPE"])
    fake_yahoo(monkeypatch, closes() * -1)
    with pytest.raises(DataError, match="positive"):
        download(["A", "B"])


def test_yahoo_failures_are_explained(monkeypatch):
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: pd.DataFrame())
    with pytest.raises(DataError, match="returned no prices"):
        download()

    def broken(*args, **kwargs):
        raise ConnectionError("offline")

    monkeypatch.setattr(yfinance, "download", broken)
    with pytest.raises(DataError, match="offline"):
        download()
