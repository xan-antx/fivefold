"""Checks on the real saved data. Nothing here looks at results after 2023."""
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from fivefold.config import RAW, load_config
from fivefold.data import load_dataset
from fivefold.download import parse_mto

END = "2020-03-20"


@pytest.fixture(scope="module")
def data():
    return load_dataset(END)


def test_load_dataset_stops_at_the_end_date(data):
    for name, table in vars(data).items():
        assert table.index.max() <= pd.Timestamp(END), name
    assert data.days[-1] == pd.Timestamp(END)


def test_cut_data_equals_the_start_of_longer_data(data):
    longer = load_dataset("2021-06-30")
    for name, table in vars(data).items():
        assert table.equals(getattr(longer, name).loc[:END]), name


def test_ten_stocks_with_complete_prices(data):
    assert list(data.close.columns) == load_config()["universe"]
    assert data.close.notna().all().all()


def test_closed_day_is_dropped_and_empty_bar_is_repaired():
    fixes = pd.read_csv(RAW / "corrections.csv", parse_dates=["date"])
    dropped = fixes[fixes["action"] == "drop"]["date"].unique()
    repaired = fixes[fixes["action"] == "replace"]
    data = load_dataset(load_config()["data"]["end"])
    assert not set(dropped) & set(data.days)
    for fix in repaired.itertuples():
        assert data.volume.at[fix.date, fix.stock] > 0
        assert data.high.at[fix.date, fix.stock] > data.low.at[fix.date, fix.stock]
        assert np.isclose(data.close.at[fix.date, fix.stock], fix.close)


MTO = "Title\n10,MTO,02012015,1,2\n20,1,INFY,EQ,200,150,75.00\n20,2,INFY,BE,10,10,100.00\n20,3,OTHER,EQ,5,5,100.00\n"


def test_parse_delivery_file():
    assert parse_mto(MTO, datetime(2015, 1, 2), {"INFY"}) == [("INFY", 200, 150, 75.0)]


def test_delivery_file_of_another_day_is_rejected():
    assert parse_mto(MTO, datetime(2015, 1, 5), {"INFY"}) is None
