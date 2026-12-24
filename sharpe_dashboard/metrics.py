"""Risk and return measures in plain pandas. Every function takes one column per stock."""

import pandas as pd

TRADING_DAYS = 252
DEFAULT_RISK_FREE = 0.065  # a year, roughly what Indian government bonds pay


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change().iloc[1:]


def excess_returns(prices: pd.DataFrame, risk_free: float = DEFAULT_RISK_FREE) -> pd.DataFrame:
    """Daily returns above what risk-free money earned that day."""
    return daily_returns(prices) - ((1 + risk_free) ** (1 / TRADING_DAYS) - 1)


def total_return(prices: pd.DataFrame) -> pd.Series:
    return prices.iloc[-1] / prices.iloc[0] - 1


def annual_return(prices: pd.DataFrame) -> pd.Series:
    """The steady yearly growth rate that gives the same total return."""
    years = (prices.index[-1] - prices.index[0]).days / 365.25
    return (prices.iloc[-1] / prices.iloc[0]) ** (1 / years) - 1


def volatility(prices: pd.DataFrame) -> pd.Series:
    return daily_returns(prices).std() * TRADING_DAYS**0.5


def sharpe(prices: pd.DataFrame, risk_free: float = DEFAULT_RISK_FREE) -> pd.Series:
    """Excess return per unit of all volatility."""
    excess = excess_returns(prices, risk_free)
    return excess.mean() / excess.std() * TRADING_DAYS**0.5


def sortino(prices: pd.DataFrame, risk_free: float = DEFAULT_RISK_FREE) -> pd.Series:
    """Excess return per unit of downside volatility.

    Good days count as zero in the downside, and still count as days. Averaging over the bad days
    only is a common mistake that makes rare losses look as risky as frequent ones.
    """
    excess = excess_returns(prices, risk_free)
    downside = (excess.clip(upper=0) ** 2).mean() ** 0.5
    return excess.mean() / downside * TRADING_DAYS**0.5


def drawdowns(prices: pd.DataFrame) -> pd.DataFrame:
    """How far each day's price is below its highest price so far."""
    return prices / prices.cummax() - 1


def max_drawdown(prices: pd.DataFrame) -> pd.Series:
    return drawdowns(prices).min()
