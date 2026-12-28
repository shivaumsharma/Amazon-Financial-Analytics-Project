from pathlib import Path

import pandas as pd
import pytest

from quarterly import add_quarterly_metrics, load_quarterly

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def root():
    return ROOT


@pytest.fixture
def amazon():
    return add_quarterly_metrics(load_quarterly(ROOT / "data" / "amazon_quarterly.csv"))


@pytest.fixture
def later():
    return load_quarterly(ROOT / "data" / "amazon_quarterly_holdout.csv")


@pytest.fixture
def indian():
    return load_quarterly(ROOT / "data" / "indian_quarterly.csv")


@pytest.fixture
def annual():
    return pd.read_excel(ROOT / "data" / "Amazon_raw_data.xlsx")
