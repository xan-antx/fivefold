"""Indian trading costs for shares held overnight."""


def buy_price(price, costs):
    """We assume we always pay slightly more than the market price."""
    return price * (1 + costs["slippage"] * costs["multiplier"])


def sell_price(price, costs):
    return price * (1 - costs["slippage"] * costs["multiplier"])


def buy_fee_rate(costs):
    """The part of the buying fees that grows with the size of the trade."""
    return costs["multiplier"] * (costs["stt"] + costs["stamp_duty"] + costs["exchange_fee"] * (1 + costs["gst"]))


def fixed_fee(costs):
    return costs["multiplier"] * costs["brokerage"] * (1 + costs["gst"])


def buy_fees(value, costs):
    return value * buy_fee_rate(costs) + fixed_fee(costs)


def sell_fees(value, costs):
    rate = costs["multiplier"] * (costs["stt"] + costs["exchange_fee"] * (1 + costs["gst"]))
    return value * rate + fixed_fee(costs)
