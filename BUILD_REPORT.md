# Build report

Read this first.

## 1. The result in five lines

1. The project is complete and works offline with one command. The strategy itself is weak.
2. Unseen test, January 2024 to 24 December 2026: **Fivefold +4.9%**, the same 10 stocks held +17.3%, the Nifty 50 +16.4%.
3. The largest fall from a peak (*maximum drawdown*) was smaller: 9.6%, against 18.8% and 15.8%.
4. On our main combined measure, *Calmar* (yearly return divided by maximum drawdown), we lost: 0.17, against 0.29 and 0.33.
5. It did not beat random trading by enough to call it skill, and three of the five factors did not help.

## 2. Phases

| Phase | State | Note |
| --- | --- | --- |
| 0 Setup and data | Done as planned | Real NSE delivery data for all years, in under 11 minutes. No fallback was needed |
| 1 Factors | Done as planned | Tests on both sides of every threshold |
| 2 Engine | Done as planned | Rebuilding equity from the trade log matches to less than 1 rupee |
| 3 Proofs | Done as planned | Leak test and log checks pass. Luck test, factor test and triple costs do not |
| 4 Freeze and final test | Changed | One setting was changed before the freeze: the stop is 4 × ATR, not 2 |
| 5 Dashboard | Done as planned | Every tab was opened in a browser |
| 6 Extras | Done as planned | Telegram was only tried in dry-run mode. Nothing was sent |
| 7 Clean-up and reports | Done as planned | README steps tested in a fresh copy, on Windows only |

## 3. What went to plan

- All data was downloaded: 10 stocks, Nifty, India VIX, S&P 500, six Wikipedia pages and 2,957 days of NSE delivery files.
- The RELIANCE 2023 and ITC 2025 demergers show no fake crash. I compared them with NSE's own files.
- The unseen test ran once, on the frozen config. A second try was refused. Its hash and commit id are saved in `results/unseen/metrics.json`.
- The leak test passed for all 30 dates, both with the future cut off and with it scrambled. A planted cheat is caught.

## 4. What was improvised, why, and its effect

- **The stop is 4 × ATR instead of 2 × ATR.** ATR is how much a stock usually moves in a day. With 2 × ATR, costs ate about 95% of the profit before costs on 2016-2021. I wrote down three alternatives and a choice rule first, then ran them on 2016-2021 only. Effect there: Calmar 0.36 instead of 0.05, and 372 trades instead of 538. **So the example card in `FIVEFOLD_PLAN.md`, with its 2 × ATR stop and 68 shares, no longer matches.**
- **Yahoo price errors were repaired.** On 18 March 2025 nine stocks had empty bars, so I used NSE prices. On 15 January 2026 Yahoo showed a day when NSE was closed, so I removed it. See `data/raw/corrections.csv`.
- **One extra comparison was added after the unseen test:** the same stocks with the same share of cash. It changed no rule.
- Smaller choices are in `PROGRESS.md`, under "Decisions I made".

## 5. What could not be done, and why

- **Not tested on a Mac.** Only Windows was available here.
- **The company snapshot** (valuation, analyst views, headlines) from the plan was not built. The build instructions do not ask for it.
- **The scheduled Telegram messages** (9:20 AM, 1:30 PM, 3:45 PM) were not built. Only a manual sender exists.
- **The demo video** is yours to record. The script is ready.

## 6. What failed or looks weak

- **It loses to holding the same stocks in all three periods**, on return and on Calmar.
- **The small drawdown is mostly cash.** On average only 41% of the money was invested. Holding the same stocks with 41% of the money gave +7.1% with an 8.8% drawdown in the unseen period. That beats us on both.
- **The luck test was not passed.** Against 1,000 random strategies we beat 41.5% on Calmar, 5.9% on return, and 96.6% on drawdown.
- **Three factors did not help** in 2016-2023: Trend, Relative strength and Fear. Without Relative strength, Calmar rises from 0.29 to 0.64. I did not remove any of them, because that would be fitting to the past.
- **Costs are heavy.** They took ₹80,260 of ₹1,28,887 in the unseen test. With triple costs, 2016-2023 loses 14.6%.
- **Targets were mostly missed.** The 1.5% month was reached in 8 of 36 unseen months. The 18% year was never reached. October 2024 lost 4.5%, more than the 4% limit.
- **Four unseen trades lost more than 1% of the account.** The worst was 1.21%, after an overnight fall.
- **The 5-session wait after a stop did not help.** Those blocked trades would have made +2.49% on average, against +2.20% for the trades taken.
- **Validation was not fully fresh.** As instructed, the proofs ran on 2016-2023 before the freeze, so I had already seen results that include 2022-2023. The choice itself used 2016-2021 only.
- **Data gaps.** Yahoo misses three real sessions, 19 India VIX values and 8 Nifty values. Crowd Panic has no data before about 20 August 2016.
- **A bug was found late.** The tightened monthly stop was still used on the first morning of the next month. It was fixed before the freeze.

## 7. Results

| Period | Who | Total return | Yearly return | Maximum drawdown | Calmar |
| --- | --- | --- | --- | --- | --- |
| Development 2016-2021 | Fivefold | +22.3% | +3.4% | 9.6% | 0.36 |
| | Same 10 stocks, held | +195.1% | +19.8% | 34.1% | 0.58 |
| | Nifty 50 | +119.0% | +14.0% | 38.4% | 0.36 |
| Validation 2022-2023 | Fivefold | +1.7% | +0.9% | 8.8% | 0.10 |
| | Same 10 stocks, held | +39.3% | +18.2% | 12.7% | 1.43 |
| | Nifty 50 | +25.0% | +11.9% | 16.5% | 0.72 |
| **Unseen 2024-2026** | **Fivefold** | **+4.9%** | **+1.6%** | **9.6%** | **0.17** |
| | Same 10 stocks, held | +17.3% | +5.5% | 18.8% | 0.29 |
| | Nifty 50 | +16.4% | +5.2% | 15.8% | 0.33 |

The stock prices include dividends. The Nifty here does not, and it has no costs.

## 8. What you must check or do, most important first

1. **Submit before 7:00 PM IST on 28 December 2026.** Nothing was pushed or published. You must do that.
2. **Check the hackathon's rules on AI help.** An AI assistant wrote the code and documents. `DESIGN_AND_AI_LOG.md` says so. Correct it if anything is not how you see it.
3. **Read `DEFENSE_GUIDE.md`**, then read `src/fivefold/engine.py` line by line until you can explain it.
4. **Decide if you are happy with the 4 × ATR stop.** Do not change it now, because the unseen data is used up. Be ready to explain it.
5. **Practise the five live changes** in section 7 of the guide, and undo each one.
6. **Record the 2-minute video** with `DEMO_SCRIPT.md`.
7. **If the judges use a Mac**, try the README steps on one first.
8. **Update `FIVEFOLD_PLAN.md`** if you submit it. Its example card still shows the old stop.
