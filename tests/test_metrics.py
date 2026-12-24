"""Check each measure against numbers worked out by hand."""

import numpy as np
import pandas as pd
import pytest

from sharpe_dashboard import metrics


def frame(values: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"A": values}, index=pd.bdate_range("2024-01-01", periods=len(values)))


# Daily returns: +10%, -10%, +20%
PRICES = frame([100, 110, 99, 118.8])


def test_sharpe_by_hand():
    returns = [0.1, -0.1, 0.2]
    mean = 0.2 / 3
    std = (sum((r - mean) ** 2 for r in returns) / 2) ** 0.5
    assert metrics.sharpe(PRICES, 0)["A"] == pytest.approx(mean / std * 252**0.5)


def test_sortino_counts_every_day_but_only_falls():
    downside = (0.1**2 / 3) ** 0.5  # divided by all three days, not by the one bad day
    assert metrics.sortino(PRICES, 0)["A"] == pytest.approx(0.2 / 3 / downside * 252**0.5)


def test_drawdown_is_from_the_peak_not_the_start():
    prices = frame([100, 200, 150, 180, 120, 250])
    assert metrics.max_drawdown(prices)["A"] == pytest.approx(-0.4)
    assert metrics.drawdowns(prices)["A"].iloc[-1] == 0


def test_total_and_annual_return():
    prices = pd.DataFrame({"A": [100, 144]}, index=pd.to_datetime(["2022-01-01", "2024-01-01"]))
    assert metrics.total_return(prices)["A"] == pytest.approx(0.44)
    assert metrics.annual_return(prices)["A"] == pytest.approx(0.2, abs=1e-3)


def test_earning_exactly_the_risk_free_rate_has_no_excess():
    days = np.arange(253)
    prices = frame(list(100 * 1.065 ** (days / 252)))
    assert metrics.excess_returns(prices, 0.065)["A"].abs().max() < 1e-12


def test_leverage_changes_return_but_not_sharpe(prices):
    returns = metrics.daily_returns(prices[["STEADY"]])
    doubled = pd.concat([pd.DataFrame({"STEADY": [0.0]}, index=prices.index[:1]), returns * 2])
    levered = (1 + doubled).cumprod()
    assert metrics.total_return(levered)["STEADY"] > metrics.total_return(prices)["STEADY"]
    assert metrics.sharpe(levered, 0)["STEADY"] == pytest.approx(
        metrics.sharpe(prices, 0)["STEADY"]
    )


def test_higher_risk_free_rate_lowers_sharpe(prices):
    assert (metrics.sharpe(prices, 0.08) < metrics.sharpe(prices, 0.02)).all()
