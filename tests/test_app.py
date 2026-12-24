"""Run the real Streamlit script without a browser or the network."""

import pandas as pd
import pytest
import yfinance
from streamlit.testing.v1 import AppTest

from sharpe_dashboard.data import DEFAULT_STOCKS, demo_prices


@pytest.fixture
def app(monkeypatch) -> AppTest:
    close = demo_prices(3100).set_axis([f"{s}.NS" for s in DEFAULT_STOCKS], axis=1)
    close.index = pd.bdate_range("2015-01-01", periods=len(close), name="Date")
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: pd.concat({"Close": close}, axis=1))
    return AppTest.from_file("../streamlit_app.py", default_timeout=60).run()


def test_app_renders_live_and_simulated_prices(app):
    assert not app.exception
    assert "ranks first" in app.subheader[0].value
    assert "01 Apr 2020 to 30 Dec 2022" in app.caption[0].value
    assert app.subheader[1].value == "Is this period typical?"
    app.radio[0].set_value("Simulated stocks").run()
    assert not app.exception
    assert app.subheader[0].value == "ROCKET returned the most, but STEADY ranks first."


def test_app_explains_a_bad_choice(app):
    app.multiselect[0].set_value(["INFY"]).run()
    assert not app.exception
    assert "between 2 and 8" in app.error[0].value
    assert "simulated stocks" in app.info[0].value


def test_app_handles_dates_in_the_wrong_order(app):
    app.radio[1].set_value("Choose dates").run()
    app.date_input[0].set_value(pd.Timestamp("2021-06-01").date())
    app.date_input[1].set_value(pd.Timestamp("2021-01-01").date()).run()
    assert not app.exception
    assert "Only 0 shared" in app.error[0].value
