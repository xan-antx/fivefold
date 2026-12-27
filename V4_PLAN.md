# V4: rules written down before running anything

Written on 28 December 2026, before V4 was run on any period. One design only. No variants will be tried and no number will be tuned.

## Open statement

The six changes come from `WHAT_TO_CHANGE.md`, which used **all** years from 2010 to 2026. So no past result can prove V4. A good result on those years only shows that the rules do what they were built to do. The real test is the forward test from 28 December 2026.

## The rules

1. **Own all ten by default.** Each stock has a normal place of 9% of the account. The last 10% is a reserve.
2. **What proves it wrong.** Each stock has a level: 4 x ATR below its highest close since we bought it. If the price touches the level, sell **half**. The other half stays. When a weekly close is back above that level, the stock is whole again and gets a new level.
3. **Fear turned around.** When India VIX is in the highest 20% of the past year, each stock's place grows by 1 point. This uses the reserve.
4. **Buy the dip in an uptrend.** If price > EMA200 and EMA50 > EMA200, but price < EMA50, the place grows by 2 points.
5. **Delivery.** A +1 vote adds 2 points, a -1 vote takes 2 points away.
6. **Removed:** Relative strength, Crowd Panic as a vote, the no-buy rule after a -4% month, and the pause at -12%.

A stock with a broken level has half of its place. Example: 9 + 1 (fear) + 2 (dip) = 12%. If broken: 6%.

**When:** we decide after the last close of each week and trade at the next open. The level is watched every day. On the very first day all ten are bought, so that V4 starts together with holding.

**Small print:** trade only if the place is wrong by 1 point or more. Add at most 2 points per stock per week. If cash is short, stocks with a Delivery vote come first, then dips, then the alphabet. Costs are the same as before.

**What this gives up:** V4 has no limit for the whole account any more. In a crash it can fall much more than V1 to V3. The old plan promised a -4% month limit and a -12% account limit. V4 only reports them.

## What counts as success, on 2010-2015, 2016-2023 and 2024-2026

In **each** of the three periods, after costs and without interest:

1. V4 earns at least 80% of the return of holding the same ten stocks.
2. V4's largest fall is smaller than the largest fall of holding.
3. V4's Calmar is better than that of the same stocks held with V4's average cash share.

Check 3 matters most: it asks if the rules do anything that plain cash would not do. We also compare V4 with 1,000 copies of itself whose signals are moved to random dates.
