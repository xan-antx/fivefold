# Progress

Started 27 Dec 2026, 23:29 IST.

| Phase | State |
| --- | --- |
| 0 Setup and data | Done |
| 1 Factors | Done |
| 2 Engine | Done |
| 3 Proofs | In progress |
| 4 Freeze and final test | Not started |
| 5 Dashboard | Written, not yet tested |
| 6 Extras | Not started |
| 7 Clean-up and reports | Not started |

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

## Problems found

- Starting rules, development 2016-2021: +1.7% against +195.1% for holding the same stocks. Checked: this is the rules, not a bug.
- The Wikipedia page `NIFTY_50` has data only from 2016-06-21, so Crowd Panic is "missing" until about 20 August 2016.
- Yahoo has no India VIX value on 19 days and no Nifty value on 8 days. The factors vote 0 on those days.
