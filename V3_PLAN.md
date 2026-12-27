# V3: rules written down before running anything

Written on 28 December 2026, before any V3 version was run on any period.

## Goal

A steadier rule for the original ten stocks only. Other stocks are out of scope, as the student decided.

## Open statement

- The ideas below come from studying 2016-2023. V1 and V2 results on these same years were already known.
- The 2024-2026 results of V1 and V2 were known too. No 2024-2026 number is used to choose anything here.
- So no old period is "unseen" for V3. The only real test is the future: dated predictions from 28 December 2026 on.

## Why V2 swings (measured on 2016-2023)

The same V2 rules were run with the weekly decision on each of the five weekdays. That should not matter much. But 2016-2021 gave +26.3% to +45.6%, and Friday, the day V2 uses, was the luckiest. 2022-2023 gave -2.7% to +5.4%. Possible causes:

1. The stop tightens to 1 x ATR after a good month, so small moves throw us out.
2. Only 5 of 10 stocks can be held, so a close ranking decides a lot.
3. The Trend vote needs a 10-day volume balance and an RSI limit. Both flip often, so the vote is noisy.
4. Relative strength may choose stocks badly.

## The candidates. Each one adds one change to the one before

- **S1**: V2, but stops stay at 4 x ATR after a good month. The +1.5% month is only reported.
- **S2**: S1, and up to 10 stocks, at most 10% of the account each. So there is no contest for places.
- **S3**: S2, and a steadier Trend vote: +1 if price > EMA200 and EMA50 > EMA200, -1 if both are the opposite, else 0. No volume balance and no RSI.
- **S4**: S3, and Relative strength does not vote. This is the student's idea "strength only ranks". With ten places there is nothing left to rank.

Unchanged: 1% planned risk per trade, the 4 x ATR stop, no new buys after a -4% month, the pause at -12%, all costs, weekly decisions, and market votes that set the size. No other setting will be tried.

## How the choice is made

1. Run every candidate on all five weekdays. Use no interest on cash.
2. Pick the highest **middle** Calmar of the five weekdays on 2016-2021.
3. Accept it only if, in **both** 2016-2021 and 2022-2023, it beats V2 on four numbers: middle return, middle Calmar, worst weekday's return, and worst weekday's Calmar. That is 8 checks.
4. If it fails, V2 stays, and we say so.
5. The accepted version is frozen with the Friday decision, whatever weekday looked best.

After the freeze it is run once on 2024-2026, labelled "already seen period, not a test".

## Correction, added later

This plan says that no old period is unseen for V3. That was wrong. No result before 2016 had been calculated. The frozen V3 was then run once on 2010-2015, see `OLD_YEARS_PLAN.md`.
