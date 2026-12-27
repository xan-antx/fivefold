V2 COMPLETE

V3 COMPLETE (28 December 2026, branch `v3`, only the original ten stocks)

V4 AND X-RAY COMPLETE (28 December 2026, branch `v4`)

| V4 step | State |
| --- | --- |
| Compare V1, V2, V3 on 2010-2026 and find the causes | `WHAT_TO_CHANGE.md` |
| Rules and pass marks first | `V4_PLAN.md`, commit `a2c3912` |
| First run | Better than V3, 4 of 9 checks passed. Not tuned afterwards |
| X-ray | `reports/xray/`, one file per stock |
| Forward test | `forward/v4/`, first prediction written before the open of 28 December 2026 |

V4 decisions: one design only. On the first day all ten are bought, so V4 starts together with holding. A stock whose level broke is whole again after a weekly close above that level.

# Progress

| V3 step | State |
| --- | --- |
| Measure V2's swing | Done. The weekday of the decision alone moves 2016-2021 from +26.3% to +45.6% |
| Rules first | `V3_PLAN.md`, commit `456a25d` |
| Choice | S4 picked, passed all 8 checks |
| Freeze | Commit `2d19b97`, before running it on 2024-2026 |
| 2024-2026, already seen | **V3 lost 1.1%** |
| Forward test | First prediction written before the open of 28 December 2026. Run `python run.py forward` each evening after 7 PM |
| 2010-2015, years before the design | Plan first (`61478f8`), then one run. **V3 made +3.1%, holding made +115.3%. Not supported** |

V3 was not changed after any of these results. Ideas that were not tried: removing Crowd Panic, because the rules stay frozen, and using today's news as a vote, because there is no record of what was known on each past date.

# Version 2

Finished on 28 December 2026, on branch `v2`. V1 is protected by the tag `v1-final`.

| V2 step | State |
| --- | --- |
| Diagnose V1 on 2016-2023 | Done. No bug found. `results/v2/diagnosis_v1.json` |
| Rules written down first | Done. `V2_PLAN.md`, commit `e76bad1` |
| Four versions compared | Done. A+B picked, passed all four checks, accepted |
| Freeze | Done at 00:55 IST, commit `edb7112`, before any new stock data |
| Fresh test on ten new stocks | Run once at 01:00 IST. **V2 lost 2.0%** |
| Second look on the original ten | +9.8%, not unseen |
| Website | Done on the branch `ui`, on 28 December 2026. It replaces the Streamlit dashboard and shows V1 to V4 and the X-ray |
| Results as files | Done, in `reports/` |

### Website decisions I made

1. The site replays the frozen rules for each past day. One replay takes about 0.2 seconds, so the future really is not loaded.
2. The levels for "helped", "weak" and "did not help" are in `web/site.yaml`. They were chosen after the results were known and only label them.
3. The stop lines in the charts are rebuilt from the rules. A test checks that each one ends at the stop saved in the trade log.
4. Buy, sell and votes are never green or red. Those colours only mean gain and loss.
5. The design skill UI/UX Pro Max was used and is not in git. Its green accent, glow and web fonts were rejected. See `design-system/MASTER.md`.
6. The reference site is Kwala Intel. Only its order of questions was used: levels, plan, what proves it wrong, why it moved. No text, colour or picture was copied.
7. The branch `v4` was merged into `ui`. The site opens on V4, because the X-ray is the product now.
8. The X-ray files round their averages, and their sentences do not. The site shows the number from the sentence, so both agree.
9. In the Time Machine, the track record is counted again with only the weeks known on that day. It starts in 2016, because the older years are in another file.
10. V4 passed 4 of its 9 marks. The site calls that "did not help", because it is fewer than half.

### V2 decisions I made

1. "Half size" is half the shares of the normal size, rounded down.
2. The last trading day of each week comes from `data/calendar/week_ends.csv`. After the end of that list, Friday is assumed, so `today` can be a day late in a week with a Friday holiday.
3. Interest is kept in a separate pot and never used for trading, so trades are the same with and without it.
4. Random strategies in the V2 luck test draw from our own mix of full and half sizes.
5. NSE delivery files for the new stocks start in January 2023. The test starts in 2024 and the factor needs 60 sessions.
6. After the freeze, one data repair rule was fixed before the fresh test ran. It had dropped 12 August 2015 by mistake. The strategy code and frozen config did not change.
7. The extra idea A+B+D, relative strength only for ranking, arrived after the fresh test had run. It was not tried, as instructed.
8. `python run.py today` now prints V2 cards.

# Version 1

Started 27 Dec 2026, 23:29 IST.

| Phase | State |
| --- | --- |
| 0 Setup and data | Done |
| 1 Factors | Done |
| 2 Engine | Done |
| 3 Proofs | Done |
| 4 Freeze and final test | Done. Frozen in commit `244ceef`, unseen test run once at 23:51 IST on 27 Dec 2026 |
| 5 Dashboard | Done. Every tab opened in a browser and by an automatic test |
| 6 Extras | Done. Live cards work. Telegram is dry-run only, nothing was sent |
| 7 Clean-up and reports | Done |

## Decisions I made

1. Delivery data comes from the NSE MTO files for all years. They exist from 2015 to 2026 in one format. The `sec_bhavdata_full` files do not exist for 2015 and 2018. So the US market fallback is not needed. `^GSPC` is saved but not used.
2. The proof that NSE sent the right day is the date inside the file. On some holidays NSE answers with the file of the day before.
3. Yahoo had empty bars for 9 stocks on 2025-03-18, a real trading day. They are replaced with NSE prices, scaled to Yahoo's basis. Yahoo also had an invented bar on 2026-01-15, when NSE was closed. It is dropped. Both repairs are in `data/raw/corrections.csv`. The downloaded files are not changed.
4. Yahoo misses three real sessions: 2015-11-11, 2019-02-13, 2019-03-29. They are left out and reported.
5. The first order of a period comes from the close just before it, so all three curves start at the first open.
6. A share's size uses yesterday's equity and ATR, and the real opening price. Money from sales at the same open can be used.
7. A new position has a stop from the moment it is bought, so it can be stopped on its first day.
8. In a month where the target was hit, new positions also start with the tight stop. The size still uses the normal stop.
9. The 20 good Nifty sessions needed to resume are counted only after the pause began.
10. "Wait 5 sessions" means the five sessions after the stop-out are skipped. The earliest new buy is at the sixth open.
11. Positions open on the last day are valued at the last close, for us and for buy-and-hold. No sale cost is added.
12. The Nifty comparison is the price index: no dividends and no costs. Our stock prices include dividends. This flatters us and buy-and-hold a little against the Nifty.
13. Raw factor numbers are rounded to 10 decimals, so that "exactly 5 points" is not changed by computer rounding.
14. "Fills one day late" is tested by letting every buy and sell signal act one session late. Stops are resting orders and are not delayed.
15. A stock refused many days in a row counts once in the refused-trades proof.
16. Before seeing any result after 2021, three alternatives and the choice rule were written in `tools/try_settings.py`. Reason: costs took about 95% of the profit before costs on development data.
17. The highest Calmar on 2016-2021 was alternative 2, a stop of 4 x ATR, so it was chosen. The position size uses the same stop distance, so the planned risk stays at 1%. The tight stop stays at 1 x ATR.
18. A bug was fixed before the freeze: the tightened stop was still used at the first open of a new month. The three alternatives were run again after the fix, and the choice stayed the same. `results/proofs_starting_rules.json` and commit `a9ccf48` show the starting rules before this fix.
19. The monthly loss limit looks at the day of the decision. So the first new order comes after the first close of the next month.
20. In V1, the dashboard and `today` always used `config_frozen.yaml`. `backtest` and `proofs` use `config.yaml`, so practice changes show there.
21. `today` counts the current day only after 7 PM IST, when the NSE files are complete.
22. Telegram settings come from environment variables, not from the config, because the config is frozen.
23. After the unseen test, one comparison was added: the same stocks with the same share of cash. It changed no rule.
24. The first quick test of the NSE links used a browser-like User-Agent. After that, every request used an honest project name. Both worked.

## Problems found

- Starting rules, development 2016-2021, before the bug fix: +1.7% against +195.1% for holding the same stocks. Checked: this is the rules, not a bug.
- The Wikipedia page `NIFTY_50` has data only from 2016-06-21, so Crowd Panic is "missing" until about 20 August 2016.
- Yahoo has no India VIX value on 19 days and no Nifty value on 8 days. The factors vote 0 on those days.
