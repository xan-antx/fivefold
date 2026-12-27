import pandas as pd
import pytest

from fivefold import indicators as ind


def test_ema_by_hand():
    # span 3 gives weight 2 / (3 + 1) = 0.5 to the newest price
    result = ind.ema(pd.Series([10.0, 20.0, 40.0]), 3)
    assert result.isna().tolist() == [True, True, False]
    assert result.iloc[2] == 27.5  # 10 -> 15 -> 27.5


def test_rsi_by_hand():
    # changes +2, -1 with n = 2: gain 2 -> 1, loss 0 -> 0.5, so RSI = 100 * 1 / 1.5
    result = ind.rsi(pd.Series([10.0, 12.0, 11.0]), 2)
    assert result.iloc[2] == pytest.approx(66.6667, abs=1e-3)


def test_rsi_is_100_when_price_only_rises():
    assert ind.rsi(pd.Series(range(1, 30), dtype=float), 14).iloc[-1] == 100


def test_atr_counts_overnight_gaps():
    high, low, close = pd.Series([11.0, 21.0]), pd.Series([9.0, 19.0]), pd.Series([10.0, 20.0])
    # day 1 range is 2; day 2 is 21 - 10 = 11 because of the gap; Wilder with n = 2 gives 6.5
    assert ind.atr(high, low, close, 2).iloc[1] == 6.5


def test_volume_balance_by_hand():
    close, volume = pd.Series([10.0, 11.0, 10.0, 12.0]), pd.Series([5.0, 30.0, 10.0, 20.0])
    # up 30, down 10, up 20: (30 - 10 + 20) / 60
    assert ind.volume_balance(close, volume, 3).iloc[3] == pytest.approx(40 / 60)


def test_percentile_counts_today():
    assert ind.percentile(pd.Series([1.0, 2.0, 3.0, 2.5]), 4).iloc[3] == 0.75


def test_z_score_leaves_today_out_of_the_average():
    result = ind.z_score(pd.Series([1.0, 3.0, 1.0, 3.0, 10.0]), 4)
    # average 2, sample standard deviation 1.1547
    assert result.iloc[4] == pytest.approx(8 / 1.1547, abs=1e-3)


def test_sessions_in_a_row():
    condition = pd.Series([True, True, False, True, True, True])
    assert ind.sessions_in_a_row(condition).tolist() == [1, 2, 0, 1, 2, 3]
