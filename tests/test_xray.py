import json

import numpy as np
import pandas as pd
import pytest

from fivefold import xray
from fivefold.config import RAW, load_config
from fivefold.v4 import FROZEN_V4


def test_confidence_needs_enough_cases_and_a_real_difference():
    rng = np.random.default_rng(1)
    ordinary = pd.Series(rng.normal(0.01, 0.05, 800))
    assert xray.confidence(ordinary[:10], ordinary, 20)[0] == "too few cases"
    assert xray.confidence(pd.Series([0.01] * 200), ordinary, 20)[0] == "no clear edge"
    assert xray.confidence(pd.Series([0.05] * 200), ordinary, 20)[0] == "noticeable"
    assert "Worse" in xray.confidence(pd.Series([-0.03] * 200), ordinary, 20)[1]


def test_news_about_a_similar_name_is_left_out():
    assert xray.names_the_company("SBIN", {"title": "State Bank of India raises deposit rates"})
    assert not xray.names_the_company("SBIN", {"title": "Japan's SBI launches a yen stablecoin", "summary": "SBI Holdings said"})
    assert set(xray.COMPANY_NAMES) == set(load_config(FROZEN_V4)["universe"])


@pytest.fixture(scope="module")
def pages(tmp_path_factory):
    folder = tmp_path_factory.mktemp("xray")
    before, xray.OUT = xray.OUT, folder
    index = xray.build_all(RAW, "2023-06-30", with_company=False)
    xray.OUT = before
    return index, {row["stock"]: json.loads((folder / row["file"]).read_text(encoding="utf-8")) for row in index["stocks"]}


def test_ten_files_with_every_section(pages):
    index, files = pages
    assert list(files) == load_config(FROZEN_V4)["universe"]
    for page in files.values():
        assert [key for key in page if key[0].isdigit()] == ["1_answer", "2_levels", "3_plan", "4_why_it_moved", "5_company_today",
                                                             "6_track_record", "7_honest_line"]
        assert "NaN" not in json.dumps(page)


def test_levels_are_on_the_right_side_of_the_price(pages):
    for page in pages[1].values():
        price = page["2_levels"]["close"]
        assert all(row["price"] < price for row in page["2_levels"]["support"])
        assert all(row["price"] >= price for row in page["2_levels"]["resistance"])
        if not page["3_plan"]["level_broken"]:
            assert page["3_plan"]["what_proves_it_wrong"] < price


def test_track_record_uses_only_finished_cases():
    cases = xray.past_cases(load_config(FROZEN_V4), RAW, "2023-06-30")
    assert cases["date"].max() <= pd.Timestamp("2023-06-30")
    assert cases[cases["date"] > "2023-06-02"]["one month"].isna().all()  # their month was not over yet


def test_xray_of_a_past_day_never_contains_the_future():
    pages, index = xray.make_pages(RAW, "2020-03-06", with_company=False)
    assert index["uses_data_until"] == "2020-03-06"
    for page in pages.values():
        dots = page["6_track_record"]["dots"]
        assert page["chart"]["dates"][-1] == "2020-03-06"
        assert len(dots) == page["6_track_record"]["periods"]["one month"]["similar_weeks"]
        assert all(day <= "2020-02-07" for day, _ in dots)  # a month must be over before it can be counted


def test_broken_levels_show_help_and_harm():
    moments = xray.broken_levels()
    assert moments["helped_most"][0]["net_rupees"] > 0 > moments["hurt_most"][0]["net_rupees"]
    assert moments["all_sales"] > 500 and 0 < moments["helped"] < 1


def test_buying_back_is_counted_against_the_rule():
    """ICICI Bank was half sold on 28 February 2020, but some was bought back before the crash."""
    rows = [row for name in ("helped_most", "hurt_most") for row in xray.broken_levels()[name]]
    for row in rows:
        simple = (row["shares_before"] - row["shares_20_sessions_later"]) * (row["sold_at"] - row["price_20_sessions_later"])
        if row["shares_20_sessions_later"] >= row["shares_before"]:
            assert simple <= 0 or row["net_rupees"] < simple + 1
