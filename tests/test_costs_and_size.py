import pytest
from helpers import paper_config

from fivefold import costs
from fivefold.config import changed
from fivefold.decision import best_first, wants_buy, wants_sell
from fivefold.risk import position_size, raise_stop

CONFIG = paper_config()
COSTS = CONFIG["costs"]


def test_buy_fees_by_hand():
    # 1,00,000 rupees: STT 100 + stamp 15 + exchange 3 + brokerage 20 + GST 18% of 23 = 4.14
    assert costs.buy_fees(100_000, COSTS) == pytest.approx(142.14)


def test_sell_fees_have_no_stamp_duty():
    assert costs.sell_fees(100_000, COSTS) == pytest.approx(127.14)


def test_slippage_is_against_us():
    assert costs.buy_price(1000, COSTS) == pytest.approx(1000.5)
    assert costs.sell_price(1000, COSTS) == pytest.approx(999.5)


def test_multiplier_scales_every_cost():
    double = {**COSTS, "multiplier": 2}
    assert costs.buy_fees(100_000, double) == pytest.approx(2 * 142.14)
    assert costs.buy_price(1000, double) == pytest.approx(1001)


def test_size_is_the_smallest_of_three_limits():
    million = 1_000_000
    assert position_size(million, 100, 10, million, CONFIG) == 500      # risk: 10,000 / 20
    assert position_size(million, 100, 1, million, CONFIG) == 2000      # weight: 2,00,000 / 100
    # cash: (10,000 - 23.6) / (100 * 1.0011854) = 99.6
    assert position_size(million, 100, 1, 10_000, CONFIG) == 99


def test_size_can_be_zero():
    assert position_size(1_000_000, 100, 1, 50, CONFIG) == 0
    assert position_size(1_000_000, 100, float("nan"), 1e6, CONFIG) == 0


def test_buying_the_cash_limit_never_overspends():
    for cash in (150, 999, 12_345, 199_999):
        shares = position_size(1e9, 7.3, 0.001, cash, changed(CONFIG, "risk", max_weight=1))
        assert shares * 7.3 + costs.buy_fees(shares * 7.3, COSTS) <= cash


def test_stop_only_moves_up():
    assert raise_stop(90, highest_close=100, atr=2, stop_atr=2) == 96
    assert raise_stop(98, highest_close=100, atr=2, stop_atr=2) == 98


@pytest.mark.parametrize("score, own, expected", [
    (2 / 5, 1, True), (0.39, 1, False), (0.4, 0, False), (1.0, 3, True), (0.6, 1, True)])
def test_buy_threshold(score, own, expected):
    assert wants_buy(score, own, CONFIG["decision"]) == expected


@pytest.mark.parametrize("score, expected", [(-1 / 5, True), (-0.19, False), (0, False), (-1, True)])
def test_sell_threshold(score, expected):
    assert wants_sell(score, CONFIG["decision"]) == expected


def test_ranking_order():
    wanted = [("ZED", 0.6, 0.1), ("BBB", 0.4, 0.3), ("AAA", 0.4, 0.3), ("CCC", 0.4, 0.5), ("NAN", 0.4, float("nan"))]
    assert [item[0] for item in best_first(wanted)] == ["ZED", "CCC", "AAA", "BBB", "NAN"]
