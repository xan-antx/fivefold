# Build report

**This describes an older version. The app now uses the final rules: see `FINAL_RULES.md` and the first part of `BACKTEST_REPORT.md`.**

**Update, 28 December 2026: V3 for the original ten stocks. Read `V3_REPORT.md` first. V3 failed its test on 2010-2015.** It also corrects one thing below: V2's good results on the original ten were partly luck of the weekday. The rest of this file describes V1 and V2.

Read this first. **V1** is the first version. **V2** is V1 with two changes: decide once a week, and let three factors choose the stock while the other two only set the size.

## 1. The result in five lines

1. V2 was accepted by the rule written down before testing: it beat V1 in both 2016-2021 and 2022-2023.
2. **Then it failed its main test.** On ten new stocks, 2024-2026, it lost 2.0%. Holding those stocks made 26.1%.
3. On the original ten stocks it made 9.8%, against 4.9% for V1 and 17.3% for holding. This is a second look, not unseen.
4. Neither version is good enough for real money.
5. The testing method is the strong part: rules first, frozen, run once, and bad results shown.

**Open statement.** V1's 2024-2026 result was already known when V2 was designed. No 2024-2026 number was used to choose V2.

## 2. All results

Without interest on idle cash. *Maximum drawdown* is the largest fall from a peak. *Calmar* is yearly return divided by maximum drawdown.

| Period | Who | Return | Maximum drawdown | Calmar | Return with interest |
| --- | --- | --- | --- | --- | --- |
| **2024-2026, ten new stocks (main V2 test)** | **V2** | **-2.0%** | **9.4%** | **-0.07** | **+8.0%** |
| | Those stocks, held | +26.1% | 16.9% | 0.48 | +26.4% |
| | Those stocks, same cash share as V2 | +9.8% | 7.1% | 0.45 | +19.7% |
| 2024-2026, original ten | V2, second look | +9.8% | 9.3% | 0.34 | +21.1% |
| | V1, unseen at the time | +4.9% | 9.6% | 0.17 | +14.6% |
| | Original ten, held | +17.3% | 18.8% | 0.29 | +17.4% |
| | Original ten, same cash share as V2 | +6.0% | 7.5% | 0.26 | +16.3% |
| 2024-2026 | Nifty 50 | +16.4% | 15.8% | 0.33 | +16.4% |
| 2022-2023, validation | V1 | +1.7% | 8.8% | 0.10 | +6.6% |
| | A, weekly | +1.4% | 6.4% | 0.11 | +7.1% |
| | B, separate jobs | -0.2% | 9.2% | -0.01 | +4.6% |
| | **A+B = V2** | +4.2% | 8.0% | 0.26 | +9.5% |
| | Original ten, held | +39.3% | 12.7% | 1.43 | +39.4% |
| | Nifty 50 | +25.0% | 16.5% | 0.72 | +25.0% |
| 2016-2021, development | V1 | +22.3% | 9.6% | 0.36 | +41.7% |
| | A, weekly | +31.8% | 9.0% | 0.52 | +54.3% |
| | B, separate jobs | +25.1% | 10.3% | 0.37 | +44.9% |
| | **A+B = V2** | +45.6% | 8.1% | 0.80 | +68.1% |
| | Original ten, held | +195.1% | 34.1% | 0.58 | +195.1% |
| | Nifty 50 | +119.0% | 38.4% | 0.36 | +119.0% |

Interest is the RBI repo rate minus 1 percentage point. It comes from the bank, not from the rules, so it is **not trading skill**.

## 3. Why V1 was weak (2016-2023 only)

- **It traded too much.** It bought and sold about 15 times the value of the account each year. Costs took ₹2,41,956 of ₹4,87,095, about half.
- **It sat in cash.** On average 57% of the money was idle while the same stocks rose 282.3%.
- **It cut winners early.** After a month reaches +1.5%, stops tighten to 1 × ATR (the usual daily move). 327 of 509 trades ended that way.
- **It bought with stops that were too tight.** 180 buys started with that tight stop and lost ₹66,689 in total. The other 329 made ₹3,11,828.
- **No bug was found.** Every stop and every day of the account were rebuilt without the engine, and all matched.

The 4 × ATR stop was chosen from four cases on 2016-2021 only, by the highest Calmar: 2 × ATR 0.05, 3 × ATR 0.24, **4 × ATR 0.36**, and a longer wait after a stop 0.10.

## 4. Why V2 is, or is not, better

- **Better on old data.** Weekly decisions cut development costs from ₹1,65,882 to ₹1,18,888. Together with separate jobs, the return doubled in 2016-2021.
- **The warning was visible.** In 2022-2023 it beat V1 only by 4.2% to 1.7%, and beat only 23.5% of 1,000 random strategies on Calmar.
- **Not better on new stocks, as far as we can tell.** Before costs V2 made ₹36,303 there, and costs were ₹56,225. It beat only 12.9% of random strategies on Calmar. V1 was not run on the new stocks, so the two cannot be compared there.
- **The likely reason:** part of the improvement on the original ten was luck that did not carry over.

## 5. Phases

| Part | State | Note |
| --- | --- | --- |
| V1, phases 0 to 7 | Done | Protected by the tag `v1-final`. Its results and frozen config did not change |
| Diagnosis | Done as planned | `results/v2/diagnosis_v1.json` |
| Changes A, B and C | Done as planned | 22 new tests, most with hand-worked numbers |
| Choice | Done as planned | Rules committed first, then applied by code |
| Freeze and fresh test | Done, one data fix in between | See section 6 |
| Dashboard | Replaced later | The website is in `website/`, see `V4_REPORT.md` |
| Results as files | Done | `reports/`, start with `results.csv` |

## 6. What was improvised, and what went wrong

- **A data repair rule was fixed after the freeze, but before the fresh test ran.** It had read a missing 2015 file as "market closed". The strategy code and the frozen config did not change.
- **The comparison code crashed once** before saving any result. It was a reporting error.
- **Weeks with a Friday holiday.** Up to 24 December 2026 the last trading day of each week is known from the data. After that, `today` assumes Friday.
- **The repo rate table comes from two websites** that agree from 2016 on. Only the levels of February and December 2026 were checked on RBI pages.
- **The idea "relative strength only ranks"** came after the fresh test, so it was not tried.

## 7. What is still weak

- It loses to holding the stocks in every period, on return.
- On the new stocks, simply holding with the same cash share beat V2 on both return and drawdown.
- Costs are still large compared with the profit.
- The tight-stop rule looks harmful, but it was not on the list of allowed changes.
- The fresh test uses new stocks but the same market period, so it is not fully independent.
- 2024-2026 is now used up for both groups of stocks. Any next version needs new data.
- Not tested on a Mac.

## 8. What you must check or do, most important first

1. **Submit before 7:00 PM IST today, 28 December 2026.** Nothing was pushed. The work is on the branch `v2`.
2. **Connect the new dashboard.** The one here shows V1. Your other copy can read everything from `reports/`.
3. **Check the hackathon's rules on AI help.** `AI_LOG.md` says that an AI assistant wrote the code and documents.
4. **Learn `DEFENSE_GUIDE.md`**, then `engine.py` and `decision.py`.
5. **Say the bad result first** in the interview: V2 lost 2.0% on new stocks.
6. **Record the video** with `DEMO_SCRIPT.md`, after checking its "Show" lines against the new screens.
