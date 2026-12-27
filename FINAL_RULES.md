# The final rules, written down before running them

Written on 28 December 2026, before these rules were run on any period or any stock. One design. No variants will be tried, and nothing will be changed after the results.

## Why there is a final version

The hackathon asks for five factors, a profit target, a maximum loss per trade and overall, and data kept unseen until the end. The version before this one (V4) had three factors, no overall limit, and no unseen test.

## Five factors, one equal vote each

Every stock starts with 9% of the capital. Each vote adds or takes away 1%.

| Factor | +1 | -1 | Why we chose it |
| --- | --- | --- | --- |
| Trend | Price above EMA 200, and EMA 50 above EMA 200 | Both the opposite | Long trends often last for months |
| Dip | Price below EMA 50 while Trend is +1 | never | Buying a small fall in a rising trend is cheaper than buying after a rise |
| Strength | 6-month return more than 5 points above the Nifty 50 | More than 5 points below | Strong stocks often stay strong for some months |
| Delivery | Delivery at least 1.10 times normal while the price rose over 5 days | The same while the price fell | It shows if buyers really keep the shares |
| Volatility | India VIX in the highest 20% of the past year | never | Nervous markets were often good times to buy |

Equal votes are used on purpose. They leave no numbers to tune. We already know from earlier versions that Strength and Delivery helped little. They stay, because the brief asks for five factors and for evidence of whether each one helped, good or bad.

## Buying and selling

- Decide after the last close of each week. Trade at the next open. On the first day, all ten stocks are bought.
- **Stop loss:** 4 x ATR below the highest close since buying. If it is touched, sell half. A weekly close above it makes the stock whole again.
- Change a holding only if it is wrong by 1% of the capital or more. Add at most 2% per stock in one week.

## Safety limits

- **Maximum planned loss per trade: 1% of the capital.** We never buy so many shares that a fall to the stop loss would cost more than that.
- **Maximum loss overall: 12% below the highest value of the account.** Then every holding is cut to half and nothing is bought. Normal trading starts again after the Nifty 50 has closed above its EMA 200 for 20 sessions in a row, all of them after the limit was hit. The limit then starts again from that value. A fast market can fall further than 12% before we can sell.
- **Profit target: +1.5% a month.** It is measured and shown, never forced.

## The tests

1. **The ten stocks of the app, 2010 to 2026.** These years were studied before, so this is not proof.
2. **Factor test on the same data:** switch off one factor at a time.
3. **The unseen test, run once:** ten other stocks, 1 January 2024 to 24 December 2026: AXISBANK, KOTAKBANK, MARUTI, SUNPHARMA, TITAN, ASIANPAINT, NTPC, ULTRACEMCO, BAJFINANCE, TATASTEEL. No rule of this kind (own all ten, sell half) was ever run on them.

**Open statement about the unseen test.** An older version (V2) was run on these ten stocks. It lost 2.0%, and holding them made 26.1%. So we know how these stocks did as a group. The market period is also known. The prices were not used to choose any rule here.

## What we will check in the unseen test, without interest on cash

1. The largest fall is smaller than when holding the same ten stocks.
2. The return is at least 60% of the return of holding them.
3. Calmar (yearly return divided by largest fall) is better than for the same stocks with the same share of cash.
4. No planned loss per trade is above 1% of the capital.

All four results will be reported.
