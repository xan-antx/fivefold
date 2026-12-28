# Backtest report

This file is written by `python run.py report` from the files in `results/`. Nothing is typed by hand. The same numbers are in `reports/` as CSV and JSON files.

A **backtest** replays the rules on old prices. **Drawdown** is the fall from the highest point so far. **Calmar** is the yearly return divided by the maximum drawdown. Each period starts with ₹10,00,000.

# Part 1: the final rules

These are the rules of the app. They are written in `FINAL_RULES.md` and were frozen before their first run. Older versions follow in the next parts.

## The unseen test: ten other stocks, run once

Stocks: AXISBANK, KOTAKBANK, MARUTI, SUNPHARMA, TITAN, ASIANPAINT, NTPC, ULTRACEMCO, BAJFINANCE, TATASTEEL. Run at 2026-12-28T02:55:51+05:30 on commit `b53b110`. SHA-256 of the settings: `cf70d33b69573ef76bc0ff46d72f58fb07b7ea32d57aa618a926f473a8fb57e6`.

| Test | What | Total return | Yearly return | Largest fall | Calmar |
| --- | --- | --- | --- | --- | --- |
| Unseen | Fivefold | +8.7% | +2.8% | -13.7% | 0.21 |
| Unseen | Same ten stocks, held | +26.1% | +8.1% | -16.9% | 0.48 |
| Unseen | Same stocks, same share of cash | +18.9% | +6.0% | -12.8% | 0.47 |
| Unseen | Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 |

| Check written down before the test | Met? |
| --- | --- |
| Largest fall smaller than holding | yes |
| At least 60% of the return of holding | no |
| Better Calmar than the same share of cash | no |
| No planned loss above 1% | yes |

**What this proves, and what not.** These rules had never run on these stocks. But an older version had, and it was known that holding them made about 26%. The market period is the same as in the other tests.

## The ten stocks of the app

These years were studied before the rules were written, and the stocks were chosen today. So this part is not proof.

| Period | What | Total return | Yearly return | Largest fall | Calmar |
| --- | --- | --- | --- | --- | --- |
| 2010-2015 | Fivefold | +34.2% | +5.0% | -17.3% | 0.29 |
| 2010-2015 | Same ten stocks, held | +115.3% | +13.7% | -17.2% | 0.79 |
| 2010-2015 | Same stocks, same share of cash | +82.8% | +10.6% | -13.2% | 0.80 |
| 2010-2015 | Nifty 50 | +52.8% | +7.3% | -27.9% | 0.26 |
| 2016-2023 | Fivefold | +137.2% | +11.4% | -18.5% | 0.62 |
| 2016-2023 | Same ten stocks, held | +282.3% | +18.3% | -34.1% | 0.54 |
| 2016-2023 | Same stocks, same share of cash | +214.9% | +15.4% | -29.5% | 0.52 |
| 2016-2023 | Nifty 50 | +174.2% | +13.5% | -38.4% | 0.35 |
| 2024-2026 | Fivefold | +8.7% | +2.9% | -13.6% | 0.21 |
| 2024-2026 | Same ten stocks, held | +17.3% | +5.5% | -18.8% | 0.29 |
| 2024-2026 | Same stocks, same share of cash | +11.2% | +3.6% | -13.2% | 0.28 |
| 2024-2026 | Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 |

## Targets and limits

| Target or limit | App stocks, 2010-2015 | App stocks, 2016-2023 | App stocks, 2024-2026 | **Unseen stocks, 2024-2026** |
| --- | --- | --- | --- | --- |
| Months at +1.5% or more | 26 of 72 | 43 of 96 | 11 of 36 | 15 of 36 |
| Largest planned loss of one trade (limit 1%) | 1.00% | 1.00% | 1.00% | 1.00% |
| Overall limit of -12% was hit | 2011-02-10, 2011-12-20, 2015-09-01 | 2020-03-12, 2022-06-16 | 2025-02-28 | 2024-11-18 |
| Largest fall in the end | -17.3% | -18.5% | -13.6% | -13.7% |
| Worst month | -8.5% | -9.2% | -5.5% | -8.1% |

The largest fall can be more than 12%. After the limit is hit, half of the shares stay, and the limit starts again when normal trading starts again.

## Trades and costs

| Trades | App stocks, 2010-2015 | App stocks, 2016-2023 | App stocks, 2024-2026 | **Unseen stocks, 2024-2026** |
| --- | --- | --- | --- | --- |
| Buys and sales | 1119 | 1504 | 402 | 618 |
| Win rate of sales | 59% | 67% | 58% | 50% |
| Stop losses hit | 217 | 278 | 78 | 116 |
| Money invested, average | 72% | 76% | 65% | 72% |
| Fees and taxes | ₹60,981 | ₹96,445 | ₹21,542 | ₹31,046 |
| Slippage | ₹15,569 | ₹27,424 | ₹5,412 | ₹7,389 |

A sale counts as won if its price is above the average price paid, after fees.

## Did each factor help?

Each factor was switched off once. The numbers are points of return and points of Calmar that the factor added. Plus means it helped.

| Factor | Return 2010-2015 | Return 2016-2023 | Return 2024-2026 | Calmar 2010-2015 | Calmar 2016-2023 | Calmar 2024-2026 | Return was better |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Trend | -4.5 | -0.5 | -1.6 | -0.10 | -0.05 | -0.08 | in 0 of 3 periods |
| Dip | +0.4 | +1.7 | -2.8 | +0.00 | -0.00 | -0.10 | in 2 of 3 periods |
| Strength | +1.6 | -7.0 | -1.1 | +0.03 | -0.02 | -0.04 | in 1 of 3 periods |
| Delivery | -1.6 | -0.9 | -0.2 | -0.01 | +0.01 | +0.00 | in 0 of 3 periods |
| Volatility | +1.4 | +1.6 | +0.2 | +0.01 | -0.02 | +0.01 | in 3 of 3 periods |

No factor helped a lot. The larger effects come from the safety rules and from costs. The overall limit cost return, and it did not make the largest fall smaller. It stays, because the brief asks for one and the rules were frozen:

| Case | 2010-2015 | 2016-2023 | 2024-2026 |
| --- | --- | --- | --- |
| all five factors | +34.2%, fall 17.3% | +137.2%, fall 18.5% | +8.7%, fall 13.6% |
| no overall safety limit | +40.5%, fall 15.0% | +157.0%, fall 18.5% | +10.9%, fall 12.1% |
| no stop loss | +74.1%, fall 18.8% | +242.1%, fall 24.6% | +3.6%, fall 19.1% |
| costs x2 | +25.1%, fall 19.3% | +118.4%, fall 18.7% | +5.7%, fall 15.0% |
| costs x3 | +17.3%, fall 20.5% | +103.0%, fall 18.8% | +2.8%, fall 16.4% |

## Checks on the program

Leak test on 30 random days, with later prices hidden and with later prices scrambled: **passed, no earlier order changed**. The account of every day was rebuilt from the list of trades. The largest gap was ₹0.0000.

Luck test: 1,000 copies of the same rules with all votes moved to random dates. The share of copies with a worse Calmar than ours: 2010-2015 20%, 2016-2023 36%, 2024-2026 20%, unseen stocks 56%. We would need 95% to call the timing skill. So the votes do not show skill.

## Profit and loss by month and year

### App stocks, 2010-2015

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010 | -5.6% | +0.0% | +4.5% | +0.3% | -3.4% | +4.0% | +3.1% | +3.2% | +12.6% | -1.7% | +0.0% | +3.2% | **+21.1%** | +27.6% | +18.0% |
| 2011 | -8.5% | -1.6% | +3.6% | -0.6% | -0.6% | +3.9% | -1.4% | -5.5% | -1.2% | +4.1% | -4.7% | -2.5% | **-14.9%** | -13.3% | -24.6% |
| 2012 | +3.0% | +0.7% | -0.1% | -0.1% | -2.9% | +6.1% | +0.4% | +1.3% | +4.1% | -2.3% | +3.2% | -1.5% | **+12.2%** | +31.1% | +27.7% |
| 2013 | +2.3% | -3.1% | -0.3% | +2.2% | +1.3% | -1.3% | +2.3% | -2.5% | -0.2% | +7.1% | -3.4% | +1.8% | **+5.9%** | +15.2% | +6.8% |
| 2014 | -1.8% | +0.3% | +3.8% | -0.6% | +6.9% | +3.0% | +1.6% | +1.3% | +1.2% | +2.5% | +3.0% | -5.0% | **+16.9%** | +30.6% | +31.4% |
| 2015 | +4.6% | -0.6% | -4.2% | -3.2% | +2.2% | +1.1% | +0.8% | -5.8% | -0.6% | +0.6% | -0.6% | -0.3% | **-6.2%** | -1.4% | -4.1% |

### App stocks, 2016-2023

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2016 | -4.4% | -5.0% | +8.1% | +0.0% | +2.5% | +1.3% | +2.3% | +0.3% | -2.7% | +0.8% | -3.7% | -0.3% | **-1.4%** | +3.2% | +3.3% |
| 2017 | +2.6% | +4.6% | +2.6% | +1.9% | +6.1% | -0.2% | +6.5% | -1.4% | -3.1% | +6.9% | +0.7% | +0.9% | **+31.3%** | +40.4% | +28.6% |
| 2018 | +4.2% | -5.2% | -3.6% | +6.2% | +1.8% | +0.9% | +5.5% | +3.7% | -4.5% | -2.2% | +2.4% | -0.5% | **+8.1%** | +13.1% | +3.2% |
| 2019 | +1.1% | -2.1% | +6.4% | +1.6% | +1.1% | +0.3% | -3.5% | -0.4% | +1.6% | +2.9% | +0.3% | +0.1% | **+9.5%** | +18.5% | +12.0% |
| 2020 | +0.3% | -2.7% | -9.2% | +4.6% | -0.8% | +2.7% | +3.0% | -0.0% | +0.3% | +2.0% | +4.5% | +5.7% | **+9.8%** | +18.7% | +14.9% |
| 2021 | +0.1% | +3.3% | +0.6% | -2.5% | +6.0% | +1.6% | +1.0% | +8.1% | +2.1% | +1.4% | -1.8% | +0.9% | **+22.5%** | +27.9% | +24.1% |
| 2022 | +1.4% | -4.7% | +3.5% | -1.9% | -1.4% | -3.5% | +3.1% | +1.9% | -1.6% | +4.0% | +3.8% | -3.5% | **+0.5%** | +9.2% | +4.3% |
| 2023 | -1.5% | -0.7% | +0.2% | +3.3% | +1.8% | +2.5% | +3.2% | -3.0% | +1.9% | -2.9% | +2.8% | +6.5% | **+14.4%** | +18.6% | +20.0% |

### App stocks, 2024-2026

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024 | +0.9% | +2.0% | +0.5% | +1.3% | -0.0% | +2.9% | +5.9% | +1.1% | +0.9% | -4.5% | +1.9% | -2.2% | **+10.9%** | +14.4% | +8.8% |
| 2025 | -0.8% | -4.8% | +2.3% | +1.0% | +0.7% | +2.0% | -1.6% | -1.4% | +0.1% | +3.7% | +2.0% | -0.4% | **+2.5%** | +9.0% | +10.5% |
| 2026 | -1.7% | -0.8% | -5.5% | +2.3% | -1.4% | +0.6% | +0.7% | -0.3% | -3.3% | +2.1% | +6.6% | -3.1% | **-4.3%** | -6.0% | -3.2% |

### Unseen stocks, 2024-2026

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024 | -1.8% | +2.0% | +2.8% | -0.8% | -1.8% | +2.5% | +2.1% | -0.3% | +4.8% | -8.1% | -3.3% | -0.4% | **-2.8%** | +1.4% | +8.8% |
| 2025 | +1.7% | -1.7% | +4.8% | -0.1% | -0.9% | +1.7% | -2.8% | +1.7% | +1.8% | +3.3% | +0.4% | +0.6% | **+10.7%** | +19.7% | +10.5% |
| 2026 | -0.4% | +2.9% | -7.8% | +4.8% | -1.5% | +1.4% | +2.9% | -0.7% | -4.3% | -0.4% | +5.8% | -0.8% | **+1.0%** | +3.8% | -3.2% |

# Part 2: an older version, V3: a steadier rule for the original ten stocks

V3 is candidate S4 in `docs/older-versions/V3_PLAN.md`. The plan was committed before any run. It was designed on 2016-2023, and 2024-2026 was already known. Its real tests are 2010-2015, below, and the forward test in `forward/`.

## The test on 2010-2015: years before the design, run once

The plan was committed before the data was downloaded (`docs/older-versions/OLD_YEARS_PLAN.md`). No rule was changed. Crowd Panic could not vote, because Wikipedia data starts later. The ten stocks were chosen today, so all results here are flattered, also those of holding.

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +3.1% | +0.5% | -20.4% | 0.02 | +27.7% | -11.4% | 0.36 |
| same stocks, held | +115.3% | +13.7% | -17.2% | 0.79 | +115.3% | -17.2% | 0.80 |
| same stocks, same cash share | +56.8% | +7.8% | -9.6% | 0.81 | +80.1% | -7.5% | 1.38 |
| Nifty 50 | +52.8% | +7.3% | -27.9% | 0.26 | +52.8% | -27.9% | 0.26 |

214 trades, win rate 33%, 49% invested on average, costs ₹70,306, 3 pauses. Months at +1.5% or more: 18 of 72. Years at +18% or more: 0 of 6. Trades that lost more than 1%: 8.

| Year | V3 | Same stocks, held | Same stocks, same cash share | Nifty 50 |
| --- | --- | --- | --- | --- |
| 2010 | +12.1% | +27.6% | +13.6% | +18.0% |
| 2011 | -8.0% | -13.3% | -7.3% | -24.6% |
| 2012 | -0.3% | +31.1% | +16.1% | +27.7% |
| 2013 | -7.8% | +15.2% | +8.9% | +6.8% |
| 2014 | +17.2% | +30.6% | +18.9% | +31.4% |
| 2015 | -7.2% | -1.4% | -0.9% | -4.1% |

Share of 1,000 random strategies beaten: 0.1% on Calmar, 0.2% on return, 0.2% on drawdown.

| Condition written down first | Met? |
| --- | --- |
| Better Calmar than the same stocks with the same cash share | no |
| Better Calmar than 95% of random strategies | no |

**V3 is not supported by this test.** Trade-log checks: passed. Run at 2026-12-28T01:25:59+05:30 on commit `2f8c833fda`.

## How much does the result depend on the weekday of the decision?

The same rules, decided on each of the five weekdays. A big swing means that luck decides a lot.

| Version | Period | Middle return | Middle Calmar | Worst weekday | Best weekday | Swing | Trades | Costs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 2016-2021 | +41.0% | 0.72 | +38.6% | +62.9% | 24.3 points | 154 | ₹66,283 |
| S2 | 2016-2021 | +45.5% | 0.83 | +40.2% | +50.1% | 9.8 points | 207 | ₹75,483 |
| S3 | 2016-2021 | +60.0% | 0.87 | +51.2% | +62.6% | 11.3 points | 199 | ₹74,892 |
| S4 | 2016-2021 | +64.4% | 1.04 | +62.6% | +68.1% | 5.5 points | 202 | ₹76,221 |
| V2 | 2016-2021 | +30.7% | 0.55 | +26.3% | +45.6% | 19.3 points | 315 | ₹136,497 |
| S1 | 2022-2023 | +9.6% | 0.57 | +6.4% | +11.0% | 4.6 points | 64 | ₹26,331 |
| S2 | 2022-2023 | +6.4% | 0.30 | +3.6% | +7.1% | 3.5 points | 92 | ₹30,180 |
| S3 | 2022-2023 | +8.7% | 0.42 | +6.9% | +10.4% | 3.4 points | 88 | ₹28,004 |
| S4 | 2022-2023 | +5.7% | 0.25 | -0.1% | +8.8% | 8.9 points | 90 | ₹29,216 |
| V2 | 2022-2023 | +3.2% | 0.20 | -2.7% | +5.4% | 8.1 points | 127 | ₹56,935 |
| S4 | 2024-2026, already seen | -2.9% | -0.07 | -3.1% | +2.3% | 5.4 points | 94 | ₹30,618 |
| V2 | 2024-2026, already seen | +1.8% | 0.07 | -1.2% | +9.8% | 11.0 points | 124 | ₹52,249 |

Picked: **S4**. Checks passed against V2: 8 of 8.

## The frozen V3, decided on Fridays

### 2016-2021, used to choose

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +64.5% | +8.6% | -8.3% | 1.04 | +81.0% | -7.3% | 1.43 |
| same stocks, held | +195.1% | +19.8% | -34.1% | 0.58 | +195.1% | -34.1% | 0.58 |
| same stocks, same cash share | +108.1% | +13.0% | -24.3% | 0.53 | +121.9% | -22.6% | 0.63 |
| Nifty 50 | +119.0% | +14.0% | -38.4% | 0.36 | +119.0% | -38.4% | 0.36 |

### 2022-2023, used to accept

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +8.8% | +4.3% | -9.3% | 0.47 | +12.7% | -9.2% | 0.68 |
| same stocks, held | +39.3% | +18.2% | -12.7% | 1.43 | +39.4% | -12.7% | 1.43 |
| same stocks, same cash share | +23.4% | +11.2% | -7.7% | 1.44 | +27.4% | -7.6% | 1.71 |
| Nifty 50 | +25.0% | +11.9% | -16.5% | 0.72 | +25.0% | -16.5% | 0.72 |

### 2024-2026, already seen, not a test

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | -1.1% | -0.4% | -10.9% | -0.03 | +8.0% | -9.4% | 0.28 |
| same stocks, held | +17.3% | +5.5% | -18.8% | 0.29 | +17.4% | -18.8% | 0.30 |
| same stocks, same cash share | +7.2% | +2.3% | -8.9% | 0.26 | +16.4% | -6.6% | 0.79 |
| Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 | +16.4% | -15.8% | 0.33 |

## V3 proofs

Leak test: **passed**. Trade-log checks: **passed**. The luck test for V3 is in the next part, with the others.

| Case, 2016-2023 | Total return | Calmar |
| --- | --- | --- |
| without nothing | +79.5% | 0.82 |
| without trend | +63.2% | 1.18 |
| without delivery | +79.6% | 0.85 |
| without fear | +97.9% | 0.96 |
| without panic | +78.9% | 0.82 |
| costs x1 | +79.5% | 0.82 |
| costs x2 | +64.1% | 0.65 |
| costs x3 | +49.9% | 0.45 |
| signals acted on one day late | +75.1% | 0.75 |

## A rough range for the next 12 months

Past days from 2016-2026 were redrawn in blocks of 20, 5,000 times. It assumes the future behaves like the past, and most of those years were used to choose V3, so it is probably too hopeful. It is not a forecast.

| What | Bad year, 1 in 10 | Middle year | Good year, 1 in 10 | Chance of a loss | Bad largest fall, 1 in 10 |
| --- | --- | --- | --- | --- | --- |
| Fivefold | -5.0% | +5.6% | +17.2% | 25% | -11.3% |
| same stocks, held | -4.7% | +17.5% | +41.2% | 15% | -22.9% |
| Nifty 50 | -9.2% | +13.5% | +35.9% | 22% | -24.6% |

# Part 3: an older version, V2

**Open statement.** V1's result for 2024-2026 was already known when V2 was designed. No 2024-2026 number was used to choose V2. The rules for choosing were committed before any V2 version was run (`docs/older-versions/V2_PLAN.md`).

**V2 is V1 with two changes.** A: decide once a week. B: factors 1 to 3 choose the stock, factors 4 and 5 only set the size.

**Interest** means the RBI repo rate minus 1 percentage point on idle cash. It is shown apart. It is not trading skill.

## The main V2 test: ten new stocks, 2024-2026, run once

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | -2.0% | -0.7% | -9.4% | -0.07 | +8.0% | -6.9% | 0.38 |
| same stocks, held | +26.1% | +8.1% | -16.9% | 0.48 | +26.4% | -16.8% | 0.49 |
| same stocks, same cash share | +9.8% | +3.2% | -7.1% | 0.45 | +19.7% | -5.9% | 1.05 |
| Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 | +16.4% | -15.8% | 0.33 |

Limit of this test: the stocks are new, but the market period is the same. Run at 2026-12-28T01:00:04+05:30 on commit `fcd99df15e`, frozen config SHA-256 `1a1d4209342f58541ecd32ec35a4a95b76edb57f5207475edf1ec249eb0aca07`.

Profit before costs was ₹36,303, costs were ₹56,225, so the result was -₹19,922. An independent rebuild found 0 different stops and 0 broken rules.

| Exit | Trades | Profit after costs | Average return | Win rate | Sessions held, middle one |
| --- | --- | --- | --- | --- | --- |
| open at end | 5 | ₹102 | -0.30% | 20% | 8 |
| sell signal | 17 | -₹37,697 | -1.88% | 24% | 10 |
| stop at 1 x ATR, after a +1.5% month | 78 | ₹289,529 | +3.66% | 58% | 12 |
| stop at 4 x ATR | 48 | -₹271,856 | -5.61% | 10% | 18 |

Profit by stock: ASIANPAINT -₹10,436, AXISBANK -₹2,484, BAJFINANCE ₹5,199, KOTAKBANK ₹21,691, MARUTI ₹37,022, NTPC ₹6,382, SUNPHARMA ₹14,661, TATASTEEL -₹36,579, TITAN -₹23,038, ULTRACEMCO -₹32,339.

## Original ten stocks, 2024-2026: V2 is a second look, not unseen

V2:

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +9.8% | +3.2% | -9.3% | 0.34 | +21.1% | -6.7% | 0.98 |
| same stocks, held | +17.3% | +5.5% | -18.8% | 0.29 | +17.4% | -18.8% | 0.30 |
| same stocks, same cash share | +6.0% | +2.0% | -7.5% | 0.26 | +16.3% | -5.4% | 0.96 |
| Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 | +16.4% | -15.8% | 0.33 |

V1, replayed only to add the interest figures:

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +4.9% | +1.6% | -9.6% | 0.17 | +14.6% | -7.9% | 0.60 |
| same stocks, held | +17.3% | +5.5% | -18.8% | 0.29 | +17.4% | -18.8% | 0.30 |
| same stocks, same cash share | +7.1% | +2.3% | -8.8% | 0.26 | +16.4% | -6.6% | 0.79 |
| Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 | +16.4% | -15.8% | 0.33 |

## How V2 was chosen

### Development 2016-2021

| Version | Total return | Yearly return | Maximum drawdown | Calmar | Trades | Costs | Invested | Return with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | +22.3% | +3.4% | -9.6% | 0.36 | 372 | ₹165,882 | 41% | +41.7% | 0.74 |
| A | +31.8% | +4.7% | -9.0% | 0.52 | 259 | ₹118,888 | 35% | +54.3% | 1.13 |
| B | +25.1% | +3.8% | -10.3% | 0.37 | 432 | ₹179,047 | 39% | +44.9% | 0.94 |
| A+B | +45.6% | +6.5% | -8.1% | 0.80 | 315 | ₹139,344 | 36% | +68.1% | 1.47 |

### Validation 2022-2023

| Version | Total return | Yearly return | Maximum drawdown | Calmar | Trades | Costs | Invested | Return with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | +1.7% | +0.9% | -8.8% | 0.10 | 142 | ₹64,605 | 49% | +6.6% | 0.42 |
| A | +1.4% | +0.7% | -6.4% | 0.11 | 105 | ₹49,731 | 42% | +7.1% | 0.65 |
| B | -0.2% | -0.1% | -9.2% | -0.01 | 168 | ₹73,024 | 48% | +4.6% | 0.28 |
| A+B | +4.2% | +2.1% | -8.0% | 0.26 | 126 | ₹56,935 | 45% | +9.5% | 0.66 |

Picked on development: **A+B**. It had to beat V1 on all four checks, without interest:

| Check | V1 | A+B | Better? |
| --- | --- | --- | --- |
| calmar in development | 0.356 | 0.802 | yes |
| total_return in development | 0.223 | 0.456 | yes |
| calmar in validation | 0.100 | 0.259 | yes |
| total_return in validation | 0.017 | 0.042 | yes |

**Accepted: yes.** The validation win is small.

V2 against every comparison, development:

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +45.6% | +6.5% | -8.1% | 0.80 | +68.1% | -6.1% | 1.47 |
| same stocks, held | +195.1% | +19.8% | -34.1% | 0.58 | +195.1% | -34.1% | 0.58 |
| same stocks, same cash share | +70.3% | +9.3% | -18.1% | 0.51 | +90.1% | -16.1% | 0.70 |
| Nifty 50 | +119.0% | +14.0% | -38.4% | 0.36 | +119.0% | -38.4% | 0.36 |

V2 against every comparison, validation:

| What | Total return | Yearly return | Maximum drawdown | Calmar | Return with interest | Drawdown with interest | Calmar with interest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fivefold | +4.2% | +2.1% | -8.0% | 0.26 | +9.5% | -7.0% | 0.66 |
| same stocks, held | +39.3% | +18.2% | -12.7% | 1.43 | +39.4% | -12.7% | 1.43 |
| same stocks, same cash share | +17.7% | +8.6% | -5.9% | 1.45 | +23.1% | -5.7% | 1.94 |
| Nifty 50 | +25.0% | +11.9% | -16.5% | 0.72 | +25.0% | -16.5% | 0.72 |

## V2 proofs

Leak test, 30 dates: **passed**. Trade-log checks: **passed**.

Luck test: the share of 1,000 random strategies that did worse than ours. We ask for 95% on Calmar before calling it skill.

| Version | Stocks | Period | Calmar | Return | Drawdown |
| --- | --- | --- | --- | --- | --- |
| V1 | original ten | 2016-2023 | 41.5% | 5.9% | 96.6% |
| V2 | original ten | 2016-2023 | 88.1% | 49.5% | 95.3% |
| V2 | original ten | 2016-2021 | 95.1% | 74.6% | 97.2% |
| V2 | original ten | 2022-2023 | 23.5% | 22.0% | 37.4% |
| V2 | ten new stocks | 2024-2026 | 12.9% | 13.6% | 44.3% |
| V2 | original ten | 2024-2026, second look | 92.4% | 93.5% | 83.1% |
| V3 | original ten | 2016-2023 | 93.7% | 13.1% | 99.6% |
| V3 | original ten | 2016-2021 | 97.0% | 23.9% | 99.9% |
| V3 | original ten | 2022-2023 | 14.3% | 13.8% | 24.8% |
| V3 | original ten | 2024-2026, already seen | 21.3% | 23.5% | 63.0% |
| V3 | original ten | 2010-2015, before the design | 0.1% | 0.2% | 0.2% |

Factor removal, 2016-2023:

| Removed | Total return | Calmar | Did the factor help? |
| --- | --- | --- | --- |
| nothing | +49.0% | 0.56 |  |
| trend | +42.1% | 0.54 | yes |
| strength | +18.9% | 0.23 | yes |
| delivery | +45.2% | 0.51 | yes |
| fear | +47.5% | 0.54 | yes |
| panic | +49.9% | 0.57 | no |

Cost stress, 2016-2023:

| Case | Total return | Maximum drawdown | Calmar |
| --- | --- | --- | --- |
| costs x1 | +49.0% | -9.1% | 0.56 |
| costs x2 | +26.9% | -11.6% | 0.26 |
| costs x3 | +6.6% | -15.1% | 0.05 |
| signals acted on one day late | +28.3% | -9.4% | 0.34 |

## Why V1 is weak, 2016-2023 only

| Measure | V1 |
| --- | --- |
| Traded per year, compared with the account | 15.2 times |
| Trades per year | 64 |
| Costs | ₹241,956, or 2.7% of the account each year |
| Profit before and after costs | ₹487,095 and ₹245,139 |
| Average cash | 57% |
| Average size of one position | 11.8% of the account |
| Return of the same stocks, held | +282.3% |

Reason for every exit:

| Exit | Trades | Profit after costs | Average return | Win rate | Sessions held, middle one |
| --- | --- | --- | --- | --- | --- |
| open at end | 1 | ₹1,129 | +0.63% | 100% | 1 |
| sell signal | 83 | -₹97,383 | -1.05% | 30% | 8 |
| stop at 1 x ATR, after a +1.5% month | 327 | ₹898,011 | +2.20% | 54% | 7 |
| stop at 4 x ATR | 98 | -₹556,617 | -4.63% | 15% | 18 |

Profit by the vote each factor gave on the day of the buy. One trade counts once for every factor, so do not add the factors up.

| Factor | Vote | Trades | Profit after costs | Average return | Win rate |
| --- | --- | --- | --- | --- | --- |
| trend | voted +1 | 334 | ₹40,233 | +0.02% | 39% |
| trend | voted +0 | 175 | ₹204,906 | +0.98% | 50% |
| strength | voted +1 | 338 | ₹172,088 | +0.44% | 44% |
| strength | voted +0 | 157 | ₹84,424 | +0.25% | 41% |
| strength | voted -1 | 14 | -₹11,374 | -0.58% | 36% |
| delivery | voted +1 | 115 | ₹110,742 | +0.64% | 45% |
| delivery | voted +0 | 388 | ₹149,642 | +0.30% | 42% |
| delivery | voted -1 | 6 | -₹15,245 | -1.85% | 17% |
| fear | voted +1 | 222 | ₹136,015 | +0.39% | 41% |
| fear | voted +0 | 231 | ₹121,017 | +0.41% | 44% |
| fear | voted -1 | 56 | -₹11,893 | -0.03% | 43% |
| panic | voted +1 | 321 | ₹155,180 | +0.40% | 45% |
| panic | voted +0 | 185 | ₹89,934 | +0.28% | 39% |
| panic | voted -1 | 3 | ₹25 | +0.23% | 33% |

After a month reaches +1.5%, the stop tightens to 1 x ATR, and new buys start with that tight stop too. Those 180 buys lost ₹66,689 in total. The other 329 buys made ₹311,828. This rule was not changed in V2, because it was not on the list of allowed changes.

After a stop, the stock was +1.9% higher on average 20 sessions later.

**Bug check: none found.** Trades that broke a rule: 0. Stops that differ from an independent rebuild: 0.

How the 4 x ATR stop was chosen: these cases were written down first and run on 2016-2021 only. The highest Calmar won.

| Case | Total return | Maximum drawdown | Calmar | Trades |
| --- | --- | --- | --- | --- |
| starting rules | +5.0% | -15.3% | 0.05 | 538 |
| 1: stop 3 x ATR instead of 2 | +22.6% | -14.5% | 0.24 | 453 |
| 2: stop 4 x ATR instead of 2 | +22.3% | -9.6% | 0.36 | 372 |
| 3: wait 20 sessions after a stop-out instead of 5 | +8.3% | -14.0% | 0.10 | 345 |

# Part 4: the first version, V1

## Results against both comparisons

| Period | What | Total return | Yearly return | Maximum drawdown | Calmar |
| --- | --- | --- | --- | --- | --- |
| Development 2016-2021 | Fivefold | +22.3% | +3.4% | -9.6% | 0.36 |
| Development 2016-2021 | Same 10 stocks, held | +195.1% | +19.8% | -34.1% | 0.58 |
| Development 2016-2021 | Nifty 50 | +119.0% | +14.0% | -38.4% | 0.36 |
| Validation 2022-2023 | Fivefold | +1.7% | +0.9% | -8.8% | 0.10 |
| Validation 2022-2023 | Same 10 stocks, held | +39.3% | +18.2% | -12.7% | 1.43 |
| Validation 2022-2023 | Nifty 50 | +25.0% | +11.9% | -16.5% | 0.72 |
| Unseen 2024-2026 | Fivefold | +4.9% | +1.6% | -9.6% | 0.17 |
| Unseen 2024-2026 | Same 10 stocks, held | +17.3% | +5.5% | -18.8% | 0.29 |
| Unseen 2024-2026 | Nifty 50 | +16.4% | +5.2% | -15.8% | 0.33 |

Our stock prices include dividends. The Nifty 50 here does not, and it has no costs.

A fair question is whether the smaller drawdown comes only from holding cash. This table buys the same 10 stocks with only the share of money that Fivefold had invested on average, and leaves the rest in cash. It was added after the unseen test and changed no rule.

| Period | In stocks | Mix return | Mix drawdown | Mix Calmar | Fivefold return | Fivefold drawdown |
| --- | --- | --- | --- | --- | --- | --- |
| Development 2016-2021 | 41% | +80.0% | -19.8% | 0.52 | +22.3% | -9.6% |
| Validation 2022-2023 | 49% | +19.1% | -6.4% | 1.45 | +1.7% | -8.8% |
| Unseen 2024-2026 | 41% | +7.1% | -8.8% | 0.26 | +4.9% | -9.6% |

## Targets and limits

| Target or limit | Development 2016-2021 | Validation 2022-2023 | Unseen 2024-2026 |
| --- | --- | --- | --- |
| Month at +1.5% or more | 16 of 72 months | 7 of 24 months | 8 of 36 months |
| Year at +18% or more | 0 of 6 years | 0 of 2 years | 0 of 3 years |
| Month never below -4% | missed, worst -4.2% | met, worst -4.0% | missed, worst -4.5% |
| Account never 12% below its peak | met, worst -9.6%, 0 pauses | met, worst -8.8%, 0 pauses | met, worst -9.6%, 0 pauses |
| No trade loses more than 1% of the account | 11 trades did, worst 1.05% | 2 trades did, worst 1.13% | 4 trades did, worst 1.21% |

## Trades and costs

| Trading | Development 2016-2021 | Validation 2022-2023 | Unseen 2024-2026 |
| --- | --- | --- | --- |
| Trades | 372 | 142 | 167 |
| Win rate, closed trades | 42% | 43% | 40% |
| Average win | ₹6,998 | ₹5,187 | ₹6,343 |
| Average loss | -₹4,107 | -₹3,748 | -₹3,574 |
| Sessions held, median | 9 | 9 | 10 |
| Money invested, average | 41% | 49% | 41% |
| Fees and taxes | ₹119,802 | ₹46,622 | ₹57,761 |
| Slippage | ₹46,080 | ₹17,983 | ₹22,499 |
| Profit before costs | ₹388,741 | ₹82,064 | ₹128,887 |
| Profit after costs | ₹222,859 | ₹17,459 | ₹48,628 |

## Profit and loss by month and year

### Development 2016-2021

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2016 | -0.7% | -1.7% | +1.2% | +0.3% | +0.7% | -0.0% | +0.9% | -1.3% | -2.4% | -0.5% | -4.2% | +1.4% | **-6.3%** | +3.2% | +3.3% |
| 2017 | +1.4% | +2.2% | +2.4% | +0.4% | +2.5% | +0.0% | +2.9% | -1.7% | +0.6% | +4.6% | +0.3% | +0.6% | **+17.3%** | +40.4% | +28.6% |
| 2018 | -0.3% | -1.8% | -2.3% | +4.3% | -0.1% | +0.3% | +3.7% | +1.9% | -0.1% | -2.6% | +0.8% | -1.0% | **+2.5%** | +13.1% | +3.2% |
| 2019 | -1.2% | -0.6% | +2.1% | -0.5% | -0.9% | +0.2% | -1.4% | -0.5% | +0.4% | +1.6% | +1.0% | -1.1% | **-1.1%** | +18.5% | +12.0% |
| 2020 | -2.0% | +0.4% | -0.2% | -0.5% | +0.1% | +1.6% | +0.9% | -1.7% | +2.3% | +2.3% | +0.5% | +1.5% | **+5.2%** | +18.7% | +14.9% |
| 2021 | +0.3% | -2.4% | +0.2% | -0.8% | +2.7% | +0.4% | -0.3% | +4.1% | +0.9% | +1.3% | -2.9% | +1.1% | **+4.5%** | +27.9% | +24.1% |

### Validation 2022-2023

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2022 | +0.3% | -4.0% | +2.3% | -1.2% | -1.4% | -1.2% | +3.9% | +2.0% | -1.8% | +1.3% | +0.9% | -2.6% | **-1.8%** | +14.0% | +4.1% |
| 2023 | -2.0% | +0.2% | -1.6% | +2.5% | +1.2% | +2.0% | +1.3% | -2.0% | +2.0% | -3.3% | +2.4% | +1.2% | **+3.7%** | +22.2% | +20.0% |

### Unseen 2024-2026

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Fivefold | Held | Nifty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024 | +1.5% | -0.1% | +1.0% | +1.8% | -0.3% | +1.2% | +3.3% | -0.2% | +3.2% | -4.5% | +0.7% | -0.7% | **+6.8%** | +14.4% | +8.8% |
| 2025 | -3.0% | -1.0% | +2.8% | -0.8% | -0.2% | +2.0% | -0.1% | -1.6% | +0.6% | +4.3% | +1.5% | -0.2% | **+4.1%** | +9.0% | +10.5% |
| 2026 | -0.4% | -2.4% | -2.0% | -0.1% | -1.1% | +0.5% | +0.9% | -0.3% | -3.1% | +0.9% | +2.9% | -1.5% | **-5.7%** | -6.0% | -3.2% |

## Trades that lost more than 1% of the account

| Stock | Bought | Left | Planned loss | Actual loss | Share of account | Exit |
| --- | --- | --- | --- | --- | --- | --- |
| BHARTIARTL | 2016-08-05 | 2016-09-01 | ₹9,991 | ₹10,281 | 1.03% | stop |
| SBIN | 2016-11-21 | 2017-01-03 | ₹9,292 | ₹9,347 | 1.00% | stop |
| RELIANCE | 2017-08-04 | 2017-08-11 | ₹10,421 | ₹10,828 | 1.04% | stop |
| HINDUNILVR | 2018-01-31 | 2018-02-06 | ₹10,927 | ₹11,494 | 1.05% | stop |
| LT | 2018-05-02 | 2018-05-18 | ₹10,881 | ₹11,299 | 1.03% | stop |
| LT | 2018-06-20 | 2018-06-28 | ₹10,856 | ₹11,281 | 1.04% | stop |
| ITC | 2018-09-04 | 2018-10-04 | ₹11,515 | ₹11,942 | 1.04% | stop |
| RELIANCE | 2019-07-23 | 2019-07-30 | ₹11,046 | ₹11,440 | 1.03% | stop |
| ICICIBANK | 2019-07-29 | 2019-08-05 | ₹10,947 | ₹11,357 | 1.04% | stop |
| TCS | 2019-11-01 | 2019-11-22 | ₹10,982 | ₹11,349 | 1.02% | stop |
| SBIN | 2021-11-08 | 2021-11-26 | ₹12,466 | ₹12,793 | 1.02% | stop |
| SBIN | 2022-02-01 | 2022-02-24 | ₹10,020 | ₹11,329 | 1.13% | stop |
| TCS | 2022-04-13 | 2022-05-06 | ₹9,860 | ₹10,260 | 1.04% | stop |
| HINDUNILVR | 2024-10-03 | 2024-10-23 | ₹11,063 | ₹13,601 | 1.21% | stop |
| ITC | 2024-10-09 | 2024-10-24 | ₹11,168 | ₹11,647 | 1.04% | stop |
| HINDUNILVR | 2025-12-03 | 2025-12-05 | ₹11,004 | ₹11,630 | 1.05% | stop |
| BHARTIARTL | 2026-02-10 | 2026-02-27 | ₹10,765 | ₹11,165 | 1.02% | stop |

A planned loss does not include costs, and a stop cannot protect against a price that opens far lower.

## How often each factor votes, 2016-2021

| Factor | +1 | 0 | -1 | of which missing data |
| --- | --- | --- | --- | --- |
| trend | 34% | 56% | 10% | 0% |
| strength | 44% | 27% | 29% | 1% |
| delivery | 9% | 81% | 10% | 0% |
| fear | 35% | 48% | 17% | 1% |
| panic | 46% | 51% | 3% | 11% |

Overlap between votes. 1 means two factors always agree. 0 means they are unrelated.

|  | trend | strength | delivery | fear | panic |
| --- | --- | --- | --- | --- | --- |
| trend | 1.00 | 0.38 | 0.11 | 0.14 | 0.03 |
| strength | 0.38 | 1.00 | 0.05 | -0.06 | 0.00 |
| delivery | 0.11 | 0.05 | 1.00 | 0.06 | -0.00 |
| fear | 0.14 | -0.06 | 0.06 | 1.00 | -0.01 |
| panic | 0.03 | 0.00 | -0.00 | -0.01 | 1.00 |

## Settings we tried, development data only

The three alternatives and the choice rule (highest Calmar) were written down before running them.

| Case | Total return | Maximum drawdown | Calmar | Trades |
| --- | --- | --- | --- | --- |
| starting rules | +5.0% | -15.3% | 0.05 | 538 |
| 1: stop 3 x ATR instead of 2 | +22.6% | -14.5% | 0.24 | 453 |
| 2: stop 4 x ATR instead of 2 | +22.3% | -9.6% | 0.36 | 372 |
| 3: wait 20 sessions after a stop-out instead of 5 | +8.3% | -14.0% | 0.10 | 345 |

## The six proofs, 2016-2023

### 1. Factor removal

Each factor was switched off and the test rerun. A factor helped if Calmar is lower without it. **2 of 5 helped: delivery, panic.**

| Removed | Total return | Maximum drawdown | Calmar | Trades | Did the factor help? |
| --- | --- | --- | --- | --- | --- |
| nothing | +24.5% | -9.6% | 0.29 | 509 |  |
| trend | +29.8% | -10.3% | 0.32 | 434 | no |
| strength | +47.0% | -7.7% | 0.64 | 505 | no |
| delivery | +21.1% | -10.6% | 0.23 | 480 | yes |
| fear | +45.2% | -8.8% | 0.54 | 514 | no |
| panic | +23.8% | -10.7% | 0.25 | 461 | yes |

### 2. Leak test

**Passed.** For 30 random dates we cut off all later data, and separately scrambled it. Then we compared every earlier vote, score, decision and account value.

### 3. Luck test

**Not passed.** 1,000 random strategies made about as many trades (509 on average, ours 509) with the same holding times, sizes and costs. The table shows the share of random strategies that did worse than ours.

| Measure | Fivefold | Random, middle one | Share we beat |
| --- | --- | --- | --- |
| Total return | 24.5% | 49.8% | 5.9% |
| Maximum drawdown (smaller is better) | 9.6% | 16.1% | 96.6% |
| Calmar | 0.29 | 0.32 | 41.5% |

### 4. Cost stress

| Case | Total return | Maximum drawdown | Calmar | Trades |
| --- | --- | --- | --- | --- |
| costs x1 | +24.5% | -9.6% | 0.29 | 509 |
| costs x2 | +4.3% | -13.6% | 0.04 | 488 |
| costs x3 | -14.6% | -20.1% | -0.10 | 476 |
| signals acted on one day late | +23.0% | -11.8% | 0.22 | 542 |

### 5. Refused trades

What blocked trades would have made with the same entry and exit rules. A stock blocked many days in a row counts once.

| Group | Trades | Average return | Win rate |
| --- | --- | --- | --- |
| taken by the strategy, same exit rules | 509 | +2.20% | 43% |
| all refused | 701 | +1.98% | 43% |
| refused: already holding the maximum number of stocks | 292 | +1.28% | 41% |
| refused: monthly loss limit was hit | 2 | +1.00% | 50% |
| refused: waiting after a stop-out | 407 | +2.49% | 43% |

### 6. Data and trade-log checks

| Check | Result |
| --- | --- |
| Final equity rebuilt from the trade log is within 1 rupee | pass |
| Every entry is at the next session's open plus slippage | pass |
| Every stop sale is at or below the stop | pass |
| The price really touched the stop on every stop sale | pass |
| Cash is never negative | pass |
| Never more than the maximum number of stocks | pass |
| No position above the weight limit at entry | pass |
| No planned loss above the risk limit | pass |

Data checks that need a comment:

| Check | Found |
| --- | --- |
| Repairs to Yahoo prices (corrections.csv) | 2 found: 2025-03-18 replace 9 stocks; 2026-01-15 drop 10 stocks |
| nifty: no missing trading days | 8 found: 2015-01-01; 2015-04-15; 2016-01-01; 2016-08-12; 2018-01-01; 2019-01-01; 2019-10-27; 2020-11-14 |
| vix: no missing trading days | 19 found: 2019-10-27; 2020-01-01; 2020-11-14; 2021-01-01; 2021-01-22; 2021-02-15; 2021-02-17; 2021-05-05; 2021-05-11; 2021-05-20; 2021-05-25; 2021-05-31; 2021-07-05; 2022-12-26; 2024-01-01 |
| ICICIBANK: one-day moves above 15% | 1 found: 2020-03-23 -17.8% |
| SBIN: one-day moves above 15% | 1 found: 2017-10-25 +27.7% |
| INFY: one-day moves above 15% | 1 found: 2019-10-22 -16.2% |
| LT: one-day moves above 15% | 1 found: 2020-03-23 -16.3% |
| Wikipedia: every page has a number every day | 356 found: 2015-07-01; 2015-07-02; 2015-07-03; 2015-07-04; 2015-07-05; 2015-07-06; 2015-07-07; 2015-07-08; 2015-07-09; 2015-07-10; 2015-07-11; 2015-07-12; 2015-07-13; 2015-07-14; 2015-07-15 |

## Record of the unseen test

Run once at 2026-12-27T23:51:27+05:30 on commit `244ceef19c`. SHA-256 of the frozen config: `2a06952c5a1af1b8d2e3f93b361a49470be6ff470c98e43e6f6147fbea596b1b`.
