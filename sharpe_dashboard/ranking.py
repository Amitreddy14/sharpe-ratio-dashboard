"""Turn the three risk scores into one ranking, and check how often the lesson holds."""

import pandas as pd

from sharpe_dashboard import metrics
from sharpe_dashboard.data import DataError

SCORES = ["Sharpe", "Sortino", "Max drawdown"]
MIN_DAYS = 60


def scorecard(prices: pd.DataFrame, risk_free: float = metrics.DEFAULT_RISK_FREE) -> pd.DataFrame:
    """One row per stock, best first.

    Each stock gets a place (1 is best) on each of the three scores. "Average place" is their
    mean, and the lowest wins. If two are level, the higher Sharpe goes first.
    """
    if len(prices) < MIN_DAYS:
        raise DataError(f"Only {len(prices)} shared trading days; at least {MIN_DAYS} are needed.")
    card = pd.DataFrame(
        {
            "Total return": metrics.total_return(prices),
            "Annual return": metrics.annual_return(prices),
            "Volatility": metrics.volatility(prices),
            "Sharpe": metrics.sharpe(prices, risk_free),
            "Sortino": metrics.sortino(prices, risk_free),
            "Max drawdown": metrics.max_drawdown(prices),
        }
    )
    # A drawdown is negative, so for all three scores a higher number is better.
    card["Average place"] = places(card).mean(axis=1)
    card = card.sort_values(["Average place", "Sharpe"], ascending=[True, False])
    card.insert(0, "Rank", range(1, len(card) + 1))
    card.index.name = "Stock"
    return card


def places(card: pd.DataFrame) -> pd.DataFrame:
    """Each stock's place on each score, 1 being best."""
    return card[SCORES].rank(ascending=False, method="min").astype(int)


def top_earner(card: pd.DataFrame) -> str:
    return str(card["Total return"].idxmax())


def headline(card: pd.DataFrame) -> str:
    first, earner = str(card.index[0]), top_earner(card)
    if first == earner:
        return f"{first} returned the most and also ranks first."
    return f"{earner} returned the most, but {first} ranks first."


def explain(card: pd.DataFrame) -> str:
    """Which scores put the first-ranked stock ahead of the top earner, and which did not."""
    first, earner = str(card.index[0]), top_earner(card)
    if first == earner:
        return ""
    lead = card.loc[first, SCORES].astype(float) - card.loc[earner, SCORES].astype(float)
    ahead = [s for s in SCORES if lead[s] > 0]
    behind = [s for s in SCORES if lead[s] < 0]
    text = f"{first} beats {earner} on {' and '.join(ahead)}"
    if behind:
        text += f", while {earner} is ahead on {' and '.join(behind)}"
    average = card["Average place"].astype(float)
    return (
        f"{text}. Averaged over all three scores, {first}'s place is "
        f"{average[first]:.2f} against {average[earner]:.2f}."
    )


def rolling_winners(
    prices: pd.DataFrame, days: int, risk_free: float = metrics.DEFAULT_RISK_FREE
) -> pd.DataFrame:
    """Repeat the ranking on every window of `days` prices, starting one each month.

    This shows whether one chosen period is typical or a lucky pick.
    """
    months = prices.index.to_series().dt.to_period("M")
    starts = [
        row for row in range(len(prices)) if row == 0 or months.iloc[row] != months.iloc[row - 1]
    ]
    rows = []
    for start in starts:
        window = prices.iloc[start : start + days]
        if len(window) < days:
            break
        card = scorecard(window, risk_free)
        rows.append(
            {
                "From": window.index[0],
                "To": window.index[-1],
                "Returned most": top_earner(card),
                "Ranked first": str(card.index[0]),
            }
        )
    return pd.DataFrame(rows, columns=["From", "To", "Returned most", "Ranked first"])
