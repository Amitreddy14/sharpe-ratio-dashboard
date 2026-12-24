# Sharpe Ratio Dashboard

[![CI](https://github.com/Amitreddy14/sharpe-ratio-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/Amitreddy14/sharpe-ratio-dashboard/actions/workflows/ci.yml)

The stock that returned the most isn't always the one worth holding. Risk decides that. This
dashboard scores five Nifty stocks on Sharpe, Sortino and max drawdown in pandas, then ranks them.

**[Open the live app](https://sharpe-ratio-dashboard-aelcnktjwdkxsp8famppml.streamlit.app/)**

![INFY returned the most, but ITC ranks first](docs/dashboard.png)

## Result

1 April 2020 to 30 December 2022, with a 6.5% risk-free rate:

| Rank | Stock | Total return | Sharpe | Sortino | Max drawdown | Average place |
|---|---|---|---|---|---|---|
| **1** | **ITC** | 132% | 1.10 | 1.71 | **-20%** | **1.67** |
| 2 | INFY | **167%** | **1.23** | **1.92** | -29% | 2.00 |
| 3 | RELIANCE | 141% | 1.03 | 1.60 | -21% | 2.67 |
| 4 | HDFCBANK | 99% | 0.82 | 1.27 | -23% | 3.67 |
| 5 | HINDUNILVR | 23% | 0.18 | 0.27 | -30% | 5.00 |

**INFY returned the most, but ITC ranks first.** INFY is still ahead on Sharpe and Sortino. ITC wins
on the average of the three because it had the smallest worst fall and came second on the others.

**This period was chosen because it shows that.** It is an illustration, not a typical result:

- Over 111 periods of the same length since 2015, the top earner missed first rank in 32%. INFY
  earning the most while ITC ranks first happened in only 3 of them.
- Over the five years to 23 December 2026, ITC returned the most *and* ranks first, and INFY lost 31%.

The dashboard repeats this check for any stocks and period you pick.

## Run it

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then:

```sh
uv sync
uv run streamlit run streamlit_app.py     # web app
uv run sharpe-dashboard                   # ranking and sharpe_dashboard.html
uv run sharpe-dashboard --demo            # simulated stocks, works offline
uv run sharpe-dashboard --stocks TCS SBIN LT --start 2022-01-01 --end 2025-12-31 --risk-free 7
```

Yahoo Finance revises adjusted prices after every dividend, so your numbers can differ slightly.

## How it works

With $r$ the daily return minus the daily risk-free rate:

| Score | Formula | Meaning |
|---|---|---|
| Sharpe | $\sqrt{252} \cdot \text{mean}(r) / \text{std}(r)$ | Extra return per unit of all ups and downs |
| Sortino | $\sqrt{252} \cdot \text{mean}(r) / \sqrt{\text{mean}(\min(r, 0)^2)}$ | The same, but only falls count as risk |
| Max drawdown | $\min(\text{price} / \text{highest price so far} - 1)$ | The worst fall from a peak |

Each stock gets a place from 1 to 5 on each score. The lowest average place ranks first, and a
higher Sharpe breaks a tie.

## Limits

- **Sharpe and Sortino usually agree**, so return for risk carries about two thirds of the ranking
  and drawdown one third.
- **Places ignore size and depend on the group.** Losing narrowly counts the same as losing badly,
  and adding or removing a stock can change the order of the others.
- **Negative Sharpe ratios do not compare well.** More volatility brings them closer to zero.
- The risk-free rate is one fixed number. In the example, any rate from 0% to 8% gives the same order.
- Past risk does not predict future risk. This is not investment advice.

## Layout

| File | Job |
|---|---|
| `sharpe_dashboard/data.py` | Yahoo Finance prices and simulated stocks |
| `sharpe_dashboard/metrics.py` | Sharpe, Sortino, drawdown and returns |
| `sharpe_dashboard/ranking.py` | Scorecard, ranking and the check on other periods |
| `sharpe_dashboard/periods.py` | The example period |
| `sharpe_dashboard/chart.py` | Plotly charts and the HTML report |
| `sharpe_dashboard/cli.py`, `streamlit_app.py` | Command line and web app |

## Checks

GitHub Actions runs these on every pull request and every push to `main`:

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

The tests check every score against numbers worked out by hand. They do not need the network.

## Deploy for free

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io) with GitHub.
2. Create an app from this repository: branch `main`, file `streamlit_app.py`.
3. Under advanced settings, choose Python 3.13.

Every push to `main` then redeploys the app.
