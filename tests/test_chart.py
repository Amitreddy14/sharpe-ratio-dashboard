from datetime import date

from sharpe_dashboard.chart import drawdown_lines, score_bars, stock_colors, write_report
from sharpe_dashboard.periods import years_back
from sharpe_dashboard.ranking import scorecard


def test_colors_follow_the_stock_not_the_rank(prices):
    colors = stock_colors(list(prices.columns))
    assert len(set(colors.values())) == 5
    card = scorecard(prices)
    bar = score_bars(card, "Sharpe", colors).data[0]
    assert list(bar.y) == list(card.index)
    assert list(bar.marker.color) == [colors[s] for s in card.index]


def test_drawdown_chart_compares_two_stocks(prices):
    colors = stock_colors(list(prices.columns))
    lines = drawdown_lines(prices, scorecard(prices), colors).data
    assert [line.name for line in lines] == ["STEADY", "ROCKET"]
    same = prices[["STEADY", "SLEEPY", "FADING"]]
    lines = drawdown_lines(same, scorecard(same), colors).data
    assert [line.name for line in lines] == ["STEADY", "SLEEPY"]


def test_report_is_one_offline_file(prices, tmp_path):
    path = tmp_path / "report.html"
    write_report(prices, scorecard(prices), path)
    html = path.read_text(encoding="utf-8")
    assert "ROCKET returned the most, but STEADY ranks first." in html
    assert html.count('class="plotly-graph-div"') == 6
    assert '<script src="http' not in html


def test_years_back_handles_leap_days():
    assert years_back(date(2024, 2, 29), 3) == date(2021, 2, 28)
    assert years_back(date(2026, 12, 23), 5) == date(2021, 12, 23)
