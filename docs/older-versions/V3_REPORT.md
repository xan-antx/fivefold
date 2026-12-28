# V3 report: only the original ten stocks

Read this first.

## 1. The answer in five lines

**The most important result: V3 failed its test on 2010-2015,** years that were never used to build it. It made +3.1% in six years. Holding the same ten stocks made +115.3%. See section 2.

1. V2 swung because a large part of its result was **luck of the weekday**. The same rules on Monday instead of Friday gave +26.3% instead of +45.6% in 2016-2021.
2. V3 removes most of the causes. In 2016-2021 the swing fell from 19.3 to 5.5 points, and costs fell from ₹1,36,497 to ₹76,221.
3. V3 passed all 8 checks that were written down first.
4. **But it failed outside the years it was chosen on:** +3.1% in 2010-2015 and -1.1% in 2024-2026.
5. So V3 looked good only on the years used to build it. This is called overfitting. Sixteen years of data do not show that these five factors can predict these ten stocks well enough to beat holding them.

## 2. The test on 2010-2015

I first said that no unseen past data was left. That was wrong: no result before 2016 had ever been calculated. You asked about those years, and that gave us a real test. The plan was committed before the download, the frozen V3 ran once, and no rule was changed.

| 2010-2015, without interest | Return | Largest fall | Calmar |
| --- | --- | --- | --- |
| **V3** | **+3.1%** | **20.4%** | **0.02** |
| Same ten stocks, held | +115.3% | 17.2% | 0.79 |
| Same stocks, same cash share | +56.8% | 9.6% | 0.81 |
| Nifty 50 | +52.8% | 27.9% | 0.26 |

| Year | V3 | Held |
| --- | --- | --- |
| 2010 | +12.1% | +27.6% |
| 2011 | -8.0% | -13.3% |
| 2012 | -0.3% | +31.1% |
| 2013 | -7.8% | +15.2% |
| 2014 | +17.2% | +30.6% |
| 2015 | -7.2% | -1.4% |

- **Both conditions written down first were missed.** V3 had to beat the same stocks with the same cash share, and 95% of random strategies. It beat only 0.1% of 1,000 random strategies on Calmar.
- **It lost the small falls too.** V3's largest fall was bigger than that of holding. So "it protects you in bad times" is not supported here either.
- **Why:** only 33% of the trades won. The rule bought after a rise and was stopped out in the next dip, again and again. It also paused three times after a 12% fall, and missed part of the recovery. RELIANCE and BHARTIARTL lost the most.
- **The fall was larger than the 12% limit,** because the limit starts again after each pause.
- **It is not a bug.** Every day, every stop and every trade was rebuilt without the engine, and all matched.
- **With interest on cash** V3 shows +27.7%. That is money from the bank, not from the rules.
- **Limits:** Crowd Panic could not vote, because its data starts later. The ten stocks were chosen today, which flatters all rows.

## 3. What was changed in V3, and why

| Cause of the swing | Change in V3 |
| --- | --- |
| Stops tightened after a good month, so small moves threw us out | The stop stays at 4 × ATR (the usual daily move) |
| Ten stocks fought for five places, so a close ranking decided a lot | Up to ten stocks, at most 10% each |
| The Trend vote used 10-day volume and RSI, which flip often | Only two averages: price above EMA200, and EMA50 above EMA200 |
| Relative strength may choose badly | It does not vote any more. This was your idea |

The 1% risk per trade, the -4% month rule, the -12% pause, all costs and weekly decisions did not change.

## 4. Results on the ten stocks, without interest

"Middle" is the middle result of the five possible decision weekdays. It is fairer than one lucky day.

| Period | V2, middle | V3, middle | V2 swing | V3 swing | Stocks held |
| --- | --- | --- | --- | --- | --- |
| 2016-2021, used to choose | +30.7% | +64.4% | 19.3 points | 5.5 points | +195.1% |
| 2022-2023, used to accept | +3.2% | +5.7% | 8.1 points | 8.9 points | +39.3% |
| 2024-2026, already seen | +1.8% | -2.9% | 11.0 points | 5.4 points | +17.3% |

- The swing did **not** get smaller in 2022-2023.
- **A correction:** I reported V2's +9.8% on 2024-2026 as better than V1. The middle weekday gives only +1.8%. Friday was the best of the five days.
- On 2024-2026, V3 beat only 21.3% of 1,000 random strategies on Calmar.

## 5. Can it predict the future?

Not reliably, and nobody should claim it. What the project can do is write predictions down **before** the market opens and score them honestly.

- The first prediction was written at about 1:14 AM on 28 December 2026: `forward/after_2026-12-24.json`. It would buy HDFCBANK, ICICIBANK, SBIN, TCS, LT and BHARTIARTL at the next open.
- Run this each evening after 7 PM. It adds a new file and updates the score against V2, holding, and the Nifty:

```powershell
.venv\Scripts\python run.py forward
```

- A few days or weeks prove nothing. The rule makes about 34 trades a year, so a fair judgement needs a year or more.
- A rough range for the next 12 months, if the future looks like 2016-2026: a bad year -5.0%, a middle year +5.6%, a good year +17.2%. For simply holding the ten stocks: -4.7%, +17.5% and +41.2%. This is not a forecast, and it is too hopeful for V3: six of the eleven years behind it were used to choose the rules, and the 2010-2015 test was much worse.

## 6. Why I stopped tuning

I could keep changing the rules until 2024-2026 looks good. It would take an hour, and it would mean nothing, because the rules would only remember those years. 2010-2015 is now used up as well. Only new days can judge a new rule.

## 7. What I suggest you pitch

Do not pitch "it beats the market". A judge can disprove that in one minute. Pitch what the data supports:

> "Most trading tools show you their best backtest. Fivefold shows you whether to believe it. It gives a clear card with entry, stop, size and reason. Then it tests that rule for leaks, luck, costs, and even the weekday. It caught my own strategy being lucky, and then failing on six years it had never seen. And from today it writes its predictions down before the market opens."

## 8. What you must do

1. **Decide which version to show.** No version has proven profit. Show V3 as the example that was tested hardest, not as a rule to follow.
2. **Learn section 0 of `DEFENSE_GUIDE.md`.**
3. **Run `forward` each evening** until the interview, and commit the new file.
4. **Update the other dashboard.** V3 is in `reports/`, on the branch `v3`. The branch `v2` still has the older text about V2.
