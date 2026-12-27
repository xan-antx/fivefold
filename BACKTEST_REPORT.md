# Backtest report

This file is written by `python run.py report` from the files in `results/`. Nothing is typed by hand.

A **backtest** replays the rules on old prices. **Drawdown** is the fall from the highest point so far. **Calmar** is the yearly return divided by the maximum drawdown. Each period starts with ₹10,00,000.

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
