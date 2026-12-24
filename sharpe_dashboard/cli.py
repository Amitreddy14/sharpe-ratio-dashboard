"""Command line entry point."""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from sharpe_dashboard.chart import PERCENT, write_report
from sharpe_dashboard.data import DEFAULT_STOCKS, DataError, demo_prices, download
from sharpe_dashboard.metrics import DEFAULT_RISK_FREE
from sharpe_dashboard.periods import EXAMPLE
from sharpe_dashboard.ranking import headline, scorecard


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        prices = demo_prices() if args.demo else download(args.stocks, args.start, args.end)
        card = scorecard(prices, args.risk_free / 100)
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"{prices.index[0]:%Y-%m-%d} to {prices.index[-1]:%Y-%m-%d}, {len(prices):,} days\n")
    formats = {c: "{:.1%}".format if c in PERCENT else "{:.2f}".format for c in card.columns[1:]}
    print(card.to_string(formatters=formats))
    print(f"\n{headline(card)}")
    write_report(prices, card, args.output)
    print(f"Report saved to {args.output}")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sharpe-dashboard",
        description="Score stocks on Sharpe, Sortino and max drawdown, then rank them.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--stocks", nargs="+", default=list(DEFAULT_STOCKS), metavar="NAME")
    parser.add_argument("--start", type=date.fromisoformat, default=EXAMPLE[0], help="YYYY-MM-DD")
    parser.add_argument("--end", type=date.fromisoformat, default=EXAMPLE[1], help="YYYY-MM-DD")
    parser.add_argument(
        "--risk-free", type=float, default=DEFAULT_RISK_FREE * 100, help="percent a year"
    )
    parser.add_argument("--demo", action="store_true", help="use simulated stocks, offline")
    parser.add_argument("--output", type=Path, default=Path("sharpe_dashboard.html"))
    return parser
