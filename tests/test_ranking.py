import pandas as pd
import pytest

from sharpe_dashboard.data import DataError
from sharpe_dashboard.ranking import (
    explain,
    headline,
    places,
    rolling_winners,
    scorecard,
    top_earner,
)


def test_top_earner_need_not_rank_first(prices):
    card = scorecard(prices)
    assert top_earner(card) == "ROCKET"
    assert card.index[0] == "STEADY"
    assert headline(card) == "ROCKET returned the most, but STEADY ranks first."
    assert headline(scorecard(prices[["STEADY", "FADING"]])) == (
        "STEADY returned the most and also ranks first."
    )


def test_explains_why_the_top_earner_lost(prices):
    text = explain(scorecard(prices))
    assert text.startswith(
        "STEADY beats ROCKET on Max drawdown, while ROCKET is ahead on Sharpe and Sortino."
    )
    assert text.endswith("1.67 against 2.00.")
    assert explain(scorecard(prices[["STEADY", "FADING"]])) == ""


def test_average_place_decides_the_rank(prices):
    card = scorecard(prices)
    assert list(card["Rank"]) == [1, 2, 3, 4, 5]
    assert card["Average place"].is_monotonic_increasing
    pd.testing.assert_series_equal(
        places(card).mean(axis=1), card["Average place"], check_names=False
    )
    assert places(card).loc[card["Max drawdown"].idxmax(), "Max drawdown"] == 1


def test_column_order_does_not_change_the_result(prices):
    pd.testing.assert_frame_equal(scorecard(prices), scorecard(prices[prices.columns[::-1]]))


def test_too_few_days_is_explained(prices):
    with pytest.raises(DataError, match="Only 59 shared"):
        scorecard(prices.iloc[:59])


def test_rolling_winners_match_a_direct_ranking(prices):
    windows = rolling_winners(prices, 500)
    assert len(windows) > 30
    assert windows["From"].dt.to_period("M").is_unique
    row = windows.iloc[7]
    window = prices.loc[row["From"] : row["To"]]
    assert len(window) == 500
    assert row["Ranked first"] == scorecard(window).index[0]


def test_no_windows_when_the_period_is_longer_than_the_history(prices):
    assert rolling_winners(prices.iloc[:100], 101).empty
