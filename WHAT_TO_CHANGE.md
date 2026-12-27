# Why V1, V2 and V3 fail, and what we can change

All years, 2010 to 24 Dec 2026, only the ten stocks. Made by `tools/xray_rules.py`. Numbers are in `results/all_years/`. No rule was changed.

## 1. All three versions side by side

| ₹10 lakh from 2010 becomes | V1 | V2 | V3 | Same ten, held | Nifty 50 |
| --- | --- | --- | --- | --- | --- |
| End of 2026 | ₹11.9 lakh | ₹14.7 lakh | ₹18.3 lakh | ₹96.5 lakh | ₹48.7 lakh |
| Years better than holding, of 17 | 2 | 2 | 2 | | |

The three periods are separate runs, joined end to end. All stocks were chosen today, so every column with stocks is flattered.

| Year | V1 | V2 | V3 | Held |
| --- | --- | --- | --- | --- |
| 2010 | +0.7% | +0.5% | +12.1% | +27.6% |
| 2011 | -7.9% | -5.1% | -8.0% | -13.3% |
| 2012 | +2.5% | -1.5% | -0.3% | +31.1% |
| 2013 | -2.5% | -4.3% | -7.8% | +15.2% |
| 2014 | +8.1% | +4.3% | +17.2% | +30.6% |
| 2015 | -9.4% | -3.8% | -7.2% | -1.4% |
| 2016 | -6.3% | -4.9% | -4.5% | +3.2% |
| 2017 | +17.3% | +16.3% | +21.3% | +40.4% |
| 2018 | +2.5% | +4.0% | +6.0% | +13.1% |
| 2019 | -1.1% | +4.8% | +3.1% | +18.5% |
| 2020 | +5.2% | +8.5% | +9.1% | +18.7% |
| 2021 | +4.5% | +11.3% | +19.1% | +27.9% |
| 2022 | -1.8% | -2.8% | +2.1% | +9.2% |
| 2023 | +3.7% | +5.3% | +6.8% | +18.6% |
| 2024 | +6.8% | +8.4% | +2.7% | +14.4% |
| 2025 | +4.1% | +6.5% | +0.4% | +9.0% |
| 2026 | -5.7% | -4.9% | -4.1% | -6.0% |

## 2. Which rule loses the money (V3 taken apart)

We start with the buy and sell votes alone, then add one rule at a time. The order matters a little.

| Rules included | 2010-2015 | 2016-2023 | 2024-2026 |
| --- | --- | --- | --- |
| Holding the ten stocks | +115.3% | +282.3% | +17.3% |
| Votes only | +54.9% | +142.2% | +10.7% |
| + costs | +51.4% | +135.1% | +9.6% |
| **+ stop at 4 × ATR** | **-1.7%** | **+101.5%** | **+2.7%** |
| + 1% risk size | +0.7% | +91.0% | +2.8% |
| + half size on fear or panic | +1.7% | +79.0% | -1.1% |
| + no buys after a -4% month | +3.4% | +79.5% | -1.1% |
| + pause at -12% = V3 | +3.1% | +79.5% | -1.1% |

- **The stop does the most damage of all rules.** We sell in a dip and buy back higher. But it is not useless: in 2016-2023 it cut the largest fall from 24.8% to 11.0%.
- **The votes lose about half of the holding return** before any other rule is added.

## 3. Which factor is right or wrong

An ordinary day was followed by these average returns over the next 20 sessions: +1.18%, +1.69% and +0.55% in the three periods.

| Signal | 2010-2015 | 2016-2023 | 2024-2026 | What it means |
| --- | --- | --- | --- | --- |
| V3 says buy | +0.64% | +1.22% | +0.39% | Worse than an ordinary day, all three times. We buy after the rise |
| V3 says sell | +1.84% | +2.91% | +0.89% | Better than an ordinary day, all three times. We sell after the fall |
| Fear low, so we buy full size | +1.13% | +1.22% | -0.49% | Worse than ordinary, all three times |
| Fear high, so we buy half size | +2.43% | +2.10% | +1.45% | Better than ordinary, all three times. **We have it backwards** |

Choosing between the ten stocks, 60 sessions ahead, a +1 vote beat a -1 vote in: Trend 9 of 17 years, Relative strength 8 of 17, V3's total 9 of 17. That is a coin flip.

Delivery is the only one with a small, steady lead over the other stocks 60 sessions after a +1: +0.84, +0.80 and +1.57 points. But it speaks on only 4% to 10% of days.

These are averages of overlapping days. They show a direction, not proof.

## 4. What we can change

| # | Change | Why | Confidence |
| --- | --- | --- | --- |
| 1 | **Own the ten stocks by default.** Factors only make a holding bigger or smaller, never zero because of one weak vote | The votes cannot choose stocks, and half the money sits in cash | Strong |
| 2 | **Replace the sell-everything stop.** When the "what proves it wrong" level breaks, sell half, and buy back when the price recovers | The stop is the largest loss. Keeping a part keeps some protection | Strong on the problem, open on the best fix |
| 3 | **Turn the Fear factor around.** High fear means add slowly, not less | Right direction in all three periods | Medium |
| 4 | **Buy on a dip inside an uptrend,** not after a strong rise | Our buy days were worse than ordinary days in all three periods | Medium |
| 5 | **Keep Delivery** as the only factor that favours one stock over another | Small lead in all three periods | Weak to medium |
| 6 | **Remove** Relative strength, Crowd Panic as a vote, the -4% month block and the -12% pause | Coin flip, silent, or no benefit | Medium |

**A fair goal:** stay close to the return of holding, with a smaller largest fall. Beating holding every year is not realistic. V1, V2 and V3 did it in 2 of 17 years, 2011 and 2026, when holding itself lost money.

**The limit:** these ideas come from all the years we have. So a good result on those years will not prove them. Only the daily forward test can.

## 5. The X-ray idea, like Kwala Intel

`kawal.ai` is an Indonesian news site. The tool you mean is Kwala Intel. Its India page says "X-ray any stock with AI. See everything in 15 seconds."

What its public pages show: levels (support, resistance, volume), a plan with "what proves it wrong", why the stock moved, a check of your own position, and answers in Indian languages. I could not see inside the app, because it needs a login. I found no backtest or track record on the pages I read. It says it is not registered with SEBI and is built to decline buy or sell requests.

Our version for ten stocks. We follow the idea, not their text or design:

| Section of one stock's X-ray | From |
| --- | --- |
| 1. The answer in one line: add, hold or reduce | The new rules |
| 2. Levels: support, resistance, 200-day average, usual daily move | Price data we have |
| 3. The plan: entry, size, and what proves it wrong | The new rules |
| 4. Why it moved: big price, volume and delivery days, with the Nifty next to it | Data we have |
| 5. Today's news and company numbers, with source and date. Never a vote | New, for today only |
| 6. **The track record: when this stock looked like this before, what happened next?** How often it rose, the average, the worst case | Our 17 years of data |
| 7. An honest confidence line, for example "this signal is close to a coin flip" | Our proofs |

Sections 6 and 7 are our difference. I found nothing like them on Kwala's public pages.

Sources: https://www.kwalaintel.com/in/, https://www.kwalaintel.com/legal/terms/, https://www.kwalaintel.com/legal/ai-disclosure/, https://www.kwalaintel.com/in/pricing/

## Outcome, added later

All six changes were built as V4. See `V4_REPORT.md`. Owning the stocks by default helped the most. Delivery, change 5, hurt a little.
