# Demo script, 2 minutes

The spoken text does not depend on the dashboard, which is being rebuilt separately. Check the "Show" lines against the final screens before recording. The card example is in `reports/examples_and_exits_v2.json`.

**0:00 Show: the decision cards**

> "This is Fivefold. It looks at ten large NSE stocks and gives one card for each: buy, hold, sell or stay out, with the entry, the stop, the size, and the reason in plain words."

> "Three factors choose the stock: trend, strength against the Nifty, and delivery. Two factors set the size: market fear, and our own idea, whether people are suddenly reading crash pages on Wikipedia."

**0:30 Show: the V1 result, then the diagnosis in `BACKTEST_REPORT.md`**

> "My first version made 4.9 percent on unseen data. Holding the same stocks made 17.3. So I asked why, using older data only. It traded too much, costs took half the profit, and more than half of the money sat in cash."

**0:55 Show: the V3 result on 2016 to 2023, then the weekday table**

> "I wrote down each change and the rule for judging it before running anything. Version 2 looked better, but part of that was luck: with another weekday, the result almost halved. So I built version 3, only for these ten stocks. It was steadier, and passed all eight checks."

**1:15 Show: the 2010 to 2015 test**

> "Then I tested it once on six years it had never seen. It made 3 percent. Holding the same stocks made 115. My rule only looked good on the years I had used to build it. Most backtests never show you this."

**1:30 Show: the `forward/` folder**

> "So now it writes its predictions to a file before the market opens, and scores them later. The future cannot be tuned."

**1:45 Close**

> "So I would not trade this with real money. But I know that because the test is honest: costs included, future hidden, rules frozen first, and the bad result shown, not hidden. Thank you."
