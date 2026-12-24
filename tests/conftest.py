import pandas as pd
import pytest

from sharpe_dashboard.data import demo_prices


@pytest.fixture
def prices() -> pd.DataFrame:
    return demo_prices()
