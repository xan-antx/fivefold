# V3 report: only the original ten stocks

Read this first.

## 1. The answer in five lines

1. V2 swung because a large part of its result was **luck of the weekday**. The same rules on Monday instead of Friday gave +26.3% instead of +45.6% in 2016-2021.
2. V3 removes most of the causes. In 2016-2021 the swing fell from 19.3 to 5.5 points, and costs fell from ₹1,36,497 to ₹76,221.
3. V3 passed all 8 checks that were written down first.
4. **But on 2024-2026 it lost 1.1%.** Holding the same ten stocks made 17.3%.
5. So V3 is steadier, not profitable. Ten years of data do not show that these five factors can predict these ten stocks well enough to beat holding them.

## 2. What was changed, and why

| Cause of the swing | Change in V3 |
| --- | --- |
| Stops tightened after a good month, so small moves threw us out | The stop stays at 4 × ATR (the usual daily move) |
| Ten stocks fought for five places, so a close ranking decided a lot | Up to ten stocks, at most 10% each |
| The Trend vote used 10-day volume and RSI, which flip often | Only two averages: price above EMA200, and EMA50 above EMA200 |
| Relative strength may choose badly | It does not vote any more. This was your idea |

The 1% risk per trade, the -4% month rule, the -12% pause, all costs and weekly decisions did not change.

## 3. Results on the ten stocks, without interest

"Middle" is the middle result of the five possible decision weekdays. It is fairer than one lucky day.

| Period | V2, middle | V3, middle | V2 swing | V3 swing | Stocks held |
| --- | --- | --- | --- | --- | --- |
| 2016-2021, used to choose | +30.7% | +64.4% | 19.3 points | 5.5 points | +195.1% |
| 2022-2023, used to accept | +3.2% | +5.7% | 8.1 points | 8.9 points | +39.3% |
| 2024-2026, already seen | +1.8% | -2.9% | 11.0 points | 5.4 points | +17.3% |

- The swing did **not** get smaller in 2022-2023.
- **A correction:** I reported V2's +9.8% on 2024-2026 as better than V1. The middle weekday gives only +1.8%. Friday was the best of the five days.
- On 2024-2026, V3 beat only 21.3% of 1,000 random strategies on Calmar.

## 4. Can it predict the future?

Not reliably, and nobody should claim it. What the project can do is write predictions down **before** the market opens and score them honestly.

- The first prediction was written at about 1:14 AM on 28 December 2026: `forward/after_2026-12-24.json`. It would buy HDFCBANK, ICICIBANK, SBIN, TCS, LT and BHARTIARTL at the next open.
- Run this each evening after 7 PM. It adds a new file and updates the score against V2, holding, and the Nifty:

```powershell
.venv\Scripts\python run.py forward
```

- A few days or weeks prove nothing. The rule makes about 34 trades a year, so a fair judgement needs a year or more.
- A rough range for the next 12 months, if the future looks like 2016-2026: a bad year -5.0%, a middle year +5.6%, a good year +17.2%. For simply holding the ten stocks: -4.7%, +17.5% and +41.2%. This is not a forecast, and it is probably too hopeful for V3.

## 5. Why I stopped tuning

I could keep changing the rules until 2024-2026 looks good. It would take an hour, and it would mean nothing, because the rules would only remember those years. The unseen data for these stocks is used up. Only new days can judge a new rule.

## 6. What I suggest you pitch

Do not pitch "it beats the market". A judge can disprove that in one minute. Pitch what the data supports:

> "Most trading tools show you their best backtest. Fivefold shows you whether to believe it. It gives a clear card with entry, stop, size and reason. Then it tests that rule for leaks, luck, costs, and even the weekday. It caught my own strategy being lucky. And from today it writes its predictions down before the market opens."

## 7. What you must do

1. **Decide which version to show.** V3 is the steadiest and cheapest rule. No version has proven profit.
2. **Learn section 0 of `DEFENSE_GUIDE.md`.**
3. **Run `forward` each evening** until the interview, and commit the new file.
4. **Update the other dashboard.** V3 is in `reports/`, on the branch `v3`. The branch `v2` still has the older text about V2.
