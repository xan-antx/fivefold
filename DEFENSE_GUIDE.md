# Defence guide

For a 15-minute live interview. Read it aloud once. Every number comes from a file in `results/`.

## 1. The project, spoken

**In 30 seconds**

> "Fivefold looks at ten large NSE stocks every evening. Five simple factors vote plus one, zero or minus one. The average vote says buy, hold, sell or stay out, and the card shows the entry, the stop, the size and the reason. Then I tested that exact rule on ten years of data, and kept three years unseen until the end. The honest result: it kept losses small, but it earned much less than just holding the stocks. I can show you exactly why."

**In 2 minutes**

> "Many small investors buy on tips. I wanted a tool that gives a clear rule and also shows the evidence for that rule, good or bad.
>
> There are five factors. Three are about the stock: is it in an uptrend with volume, is it beating the Nifty, and are buyers really taking delivery of the shares. Two are about the market: is India VIX, the fear index, high, and are people suddenly reading crash pages on Wikipedia. The last one is my own idea.
>
> Each factor votes. If the average is at least plus 0.4, and the stock's own votes agree, we buy at the next day's open. We risk about 1% of the money per trade, never put more than 20% in one stock, and a stop follows the price up.
>
> I built the rules on 2016 to 2021, checked them once on 2022 and 2023, froze them in git, and ran them once on 2024 to 2026. In that unseen period Fivefold made 4.9%. Holding the same ten stocks made 17.3%. Our largest fall was 9.6%, against 18.8%.
>
> So it was safer, but not better. Our Calmar ratio, which is return divided by the largest fall, was 0.17 against 0.29. I also compared it with 1,000 random strategies, and it did not beat them on Calmar. What I am proud of is the test itself: it cannot see the future, it includes costs, and it told me the truth."

## 2. The full flow, from data to trade

1. **Data.** Prices come from Yahoo Finance, delivery numbers from NSE, page views from Wikipedia. They are saved as CSV files.
2. **Loading.** `load_dataset(end_date)` drops every row after the date. The rest of the program cannot see later days.
3. **Factors.** Each of the five functions gives a vote, a number and a sentence.
4. **Score.** The score is the average of the five votes.
5. **Decision, after the close.** Buy at +0.4 or more, if the stock's own three votes add up to at least +1. Sell at -0.2 or less.
6. **Limits.** At most 5 stocks. No buying after a bad month, during a pause, or within 5 sessions of a stop-out.
7. **Next open.** Sales first, then buys. The size is set by the risk, the 20% limit and the cash.
8. **During the day.** If the low touches the stop, we sell.
9. **After the close.** The account is valued, the stops move up, and step 5 starts again.

## 3. The five factors

**EMA** is an average price that gives recent days more weight. **RSI** is a 0 to 100 score of how fast a price rose lately. The proofs use 2016-2023. "Helped" means the Calmar ratio was lower without the factor.

### Trend with volume
- **What:** is the stock going up, with more volume on the up days?
- **Why chosen:** trends often last for months, and volume shows that many people take part.
- **Rule:** +1 if price > 200-day EMA, 50-day EMA > 200-day EMA, and the 10-day volume balance > 0. -1 if all three are the opposite. A +1 is cancelled if RSI is above 70.
- **Real example:** HINDUNILVR, 1 Oct 2024. Price 12.9% above its 200-day average. Vote +1. The trade then lost money.
- **Weakness:** it is slow. It says "up" near the top.
- **Did it help?** No. Calmar was 0.29 with it and 0.32 without it.

### Relative strength
- **What:** did the stock beat the Nifty over 126 sessions, about 6 months?
- **Why chosen:** winners often keep winning for some months. This is called momentum.
- **Rule:** +1 if ahead by more than 5 points, -1 if behind by more than 5.
- **Real example:** ICICIBANK, 18 Sep 2026. It was 6.3 points ahead. Vote +1. This became our best unseen trade.
- **Weakness:** it overlaps with Trend. Their votes have a correlation of 0.38, the highest of all pairs.
- **Did it help?** No. It hurt the most: 0.29 with it, 0.64 without it.

### Delivery conviction
- **What:** the share of traded volume that buyers really took into their demat account, instead of selling the same day.
- **Why chosen:** it is special to India, free, and shows real buying.
- **Rule:** the 5-day average divided by the 60-day average. If at least 1.10: +1 if the price rose, -1 if it fell.
- **Real example:** SBIN, 16 Jan 2024. Delivery was 1.12 times normal while the price rose 1.8%. Vote +1. The trade ended almost flat, at -₹92.
- **Weakness:** it is silent 81% of the time.
- **Did it help?** Yes, a little. 0.29 with it, 0.23 without it.

### Fear
- **What:** India VIX shows how much movement option traders expect. We rank today against the past 252 sessions.
- **Why chosen:** big falls often come when fear is already high.
- **Rule:** +1 below the 30% rank, -1 above the 80% rank.
- **Real example:** 13 Mar 2020. VIX was at its highest of the year (rank 100%). Vote -1.
- **Weakness:** it also keeps us out of the fast recovery after a crash.
- **Did it help?** No. 0.29 with it, 0.54 without it.

### Crowd Panic (our own idea)
- **What:** daily views of six Wikipedia pages such as "Stock market crash".
- **Why chosen:** worried people read. It is free and has daily history since 2015.
- **Rule:** compare with the 60 days before, using a z-score (how many standard deviations above normal). -1 at 2 or more, +1 at 0 or less. We use views only up to two days before, because the counts are published late.
- **Real example, good:** 13 Mar 2020. The z-score was +2.7. Vote -1, in the Covid crash.
- **Real example, bad:** 1 Aug 2022. The z-score was +3.0. Total views had peaked on 29 July 2022, when the page "Recession" was in the US news. India was not in a crash.
- **Weakness:** the pages are English and read worldwide. It has no data before about 20 August 2016.
- **Did it help?** Yes, a little. 0.29 with it, 0.25 without it.

## 4. Two real trades, from the unseen period

### A winner: ICICIBANK, +₹30,721
1. **18 Sep 2026, after the close.** Close ₹1,338.90. Votes: strength +1, fear +1, the other three 0. Score 2 / 5 = +0.4, just enough. The stock's own votes add up to +1, just enough.
2. **Size.** The ATR (average daily range) was ₹21.56. The stop distance is 4 × 21.56 = ₹86.26. 1% of ₹10,43,387 is ₹10,434. Divided by 86.26, that is 120 shares.
3. **21 Sep, at the open.** Bought at ₹1,348.47. First stop ₹1,262.22. Planned loss ₹10,351.
4. **The price rose.** The highest close was ₹1,640. On 5 Nov the account reached +1.5% for the month, so stops tightened to 1 × ATR.
5. **23 Nov.** The stock opened at ₹1,639 and fell to the stop at ₹1,608.94. After slippage we got ₹1,608.14.
6. **Result.** 120 × (1,608.14 - 1,348.47) = ₹31,160. Minus fees of ₹439. Profit ₹30,721, or +19.0%.

### A loser: HINDUNILVR, -₹13,601
1. **1 Oct 2024, after the close.** Four votes in favour, none against. Score +0.8. It looked very good.
2. **Size.** ATR ₹57.62, stop distance ₹230.48. 1% of ₹11,20,817 is ₹11,208. That is 48 shares.
3. **3 Oct, at the open** (2 Oct was a holiday). Bought at ₹2,769.88. First stop ₹2,539.40. Planned loss ₹11,063.
4. **23 Oct.** The stop was ₹2,542.88, but the stock opened at ₹2,494.62, already below it. We sold at the open: ₹2,493.37 after slippage.
5. **Result.** -₹13,601, or 1.21% of the account. It is the worst loss in the unseen test.
6. **Lesson.** The rules were followed. A stop cannot protect against an overnight fall. A high score is not a promise.

To show it live: open the Decision tab, choose 1 October 2024, choose HINDUNILVR under "What happened next?", and switch on "Reveal".

## 5. The code files

All are in `src/fivefold/`.

| File | Its job | Functions to know |
| --- | --- | --- |
| `config.py` | Reads `config.yaml`. Makes changed copies for experiments. | `load_config`, `changed` |
| `download.py` | Downloads raw data and writes the manifest. Repairs empty Yahoo bars with NSE prices. | `pull`, `parse_mto`, `find_corrections` |
| `data.py` | Loads the CSV files up to a date. Checks their quality. | `load_dataset`, `read_until`, `check_data` |
| `indicators.py` | The standard formulas. Each uses only past rows. | `ema`, `rsi`, `atr`, `percentile`, `z_score` |
| `factors.py` | The five factors. Each gives votes, numbers and sentences. | `trend`, `strength`, `delivery`, `fear`, `panic` |
| `decision.py` | Turns votes into a score and a wish to buy or sell. Ranks the stocks. | `build_signals`, `wants_buy`, `wants_sell`, `best_first` |
| `risk.py` | Position size, stops, and the monthly and 12% limits. | `position_size`, `raise_stop`, `AccountLimits.update`, `why_no_buying` |
| `costs.py` | Indian taxes, fees and slippage. | `buy_price`, `buy_fees`, `sell_fees` |
| `engine.py` | Walks through history day by day. Also the two comparisons. | `run_backtest`, `fill_stop`, `close_position`, `buy_and_hold` |
| `metrics.py` | Return, drawdown, Calmar, win rate, targets. | `drawdown`, `curve_metrics`, `trade_metrics` |
| `proofs.py` | The six proofs. | `factor_removal`, `leak_check_one_day`, `random_schedule`, `follow_trade`, `check_trade_log` |
| `explain.py` | The cards and the "why" text, from templates. | `make_card`, `why`, `broken_rules`, `what_went_wrong` |
| `pipeline.py` | Joins all steps for one period. Saves the results. | `run_period`, `save_run` |
| `report.py` | Writes `BACKTEST_REPORT.md` from saved results. | `write_report`, `comparison`, `proofs_text` |
| `charts.py` | The dashboard charts. | `lines`, `return_bars`, `price_path` |
| `live.py` | Fresh cards for the next open. | `last_complete_day`, `latest_cards` |
| `telegram.py` | Optional message sender, off by default. | `offer_to_send`, `split_message` |

`run.py` is the only entry point. `app.py` is the dashboard. **If you learn only one file, learn `engine.py`.**

## 6. 25 likely questions

1. **Does it make money?** A little: +4.9% in three unseen years, after costs. Holding the same stocks made +17.3%. I would not use it with real money.
2. **Then what is it good for?** It limited falls. In early 2020 it fell 3.1% while the same stocks fell 34.1%. And it is an honest way to test an idea.
3. **Why did you lose to buy-and-hold?** Three reasons. On average only 41% of the money was invested. Costs took ₹80,260 of ₹1,28,887 profit in the unseen test. And several factors kept us out of recoveries.
4. **Is the small drawdown real skill?** Mostly not. If you hold the same stocks with 41% of the money and keep the rest in cash, you get +7.1% with an 8.8% drawdown in the unseen period. That beats us on both. In 2016-2021 our drawdown was smaller than that mix (9.6% against 19.8%), but the return was far lower too.
5. **Why these five factors?** I wanted different kinds of information: price, comparison, real buying, fear, and public attention. Each has free daily history, so it can be tested fairly.
6. **Did all factors help?** No. Only Delivery and Crowd Panic improved Calmar in 2016-2023. Trend, Relative strength and Fear made it worse.
7. **Why not remove the bad ones?** Because I learned that from the same data. Removing them after looking is fitting to the past. The right way is a new idea and new unseen data.
8. **Why these 10 stocks?** They are large, easy to trade, and from different sectors. A small list keeps every decision explainable.
9. **What is survivorship bias here?** I chose companies that are large today. Companies that failed are not in the list. That makes old results look better. I compare with holding the same 10 stocks, because it has the same bias.
10. **How do you avoid seeing the future?** Three ways. The loader drops later rows. We decide after the close and trade at the next open. And the leak test cuts or scrambles the future on 30 random dates and checks that no earlier decision changes.
11. **How do you know the leak test works?** One automatic test plants a cheat that looks one day ahead. The leak test catches it.
12. **Why trade at the next open?** After the close I know the day's data, but I can no longer trade at that price. The next open is the first real chance.
13. **Why delay Wikipedia by two days?** The counts for a day are published later. Using them at once would be a small look into the future.
14. **Did you change anything after seeing results?** Yes, before the freeze. The first rules used a 2 × ATR stop, and costs ate about 95% of the profit before costs on 2016-2021. I wrote down three alternatives and a choice rule, ran them on 2016-2021 only, and chose the 4 × ATR stop.
15. **Did you change anything after the unseen test?** No rule. I added explanations, extras and one extra comparison, the cash mix.
16. **What costs are included?** STT 0.1% on both sides, stamp duty 0.015% on buys, exchange fee 0.003%, ₹20 brokerage per order, 18% GST on the last two, and 0.05% slippage. **Slippage** is the small difference between the expected and the real price.
17. **What if costs are higher?** With double costs, 2016-2023 gives +4.3% instead of +24.5%. With triple costs it loses 14.6%. So it is fragile.
18. **What is the Calmar ratio?** Yearly return divided by the largest fall. 1.6% / 9.6% is about 0.17. I chose it before testing, because the goal was a smoother ride.
19. **What did the luck test show?** 1,000 random strategies with the same number of trades. We had a smaller drawdown than 96.6% of them, but a better return than only 5.9%, and a better Calmar than 41.5%. So I cannot claim skill.
20. **How do you choose the size?** The smallest of three: risk 1% of the account to the stop, 20% of the account, or the cash left.
21. **Can you lose more than 1% on a trade?** Yes. It happened 4 times in the unseen test, at worst 1.21%, because of costs and overnight gaps. All cases are listed in the report.
22. **Did you hit the targets?** The 1.5% month was reached in 8 of 36 unseen months. The 18% year was never reached. The 4% monthly loss limit was broken once, at -4.5%, because it stops new buys but does not sell.
23. **Why does AI not decide?** An AI model has read about the past, so testing it on old dates would be cheating. It can also give different answers to the same question. Fixed rules can be tested and explained. The "why" text comes from templates, so no AI runs inside the product.
24. **What did AI do, and what did it get wrong?** An AI assistant wrote the code and documents from my plan and rules. It made real mistakes. For example, it kept the tightened stop alive into the first day of a new month, and it wrote "Rules followed: yes" as fixed text instead of checking. Both were found and fixed. See `DESIGN_AND_AI_LOG.md`.
25. **What would you do next?** Trade less often, invest more of the money, and test the new idea on data that nobody has looked at yet. The years 2024-2026 are now used up.

## 7. Five live changes to practise

All five were really run in copies of the project. The normal result is: development +22.3%, Calmar 0.36, 372 trades; validation +1.7%.

For each one: change the line, save, run the command, look at the terminal, then undo. The dashboard uses the frozen config, so the change shows in the terminal, not in the dashboard.

Command for all five:

```powershell
.venv\Scripts\python run.py backtest
```

Undo for all five:

```powershell
git restore config.yaml src results
```

| # | File and line | Change | What happened |
| --- | --- | --- | --- |
| 1 | `config.yaml:34` | `max_positions: 5` to `3` | 225 trades instead of 372. Development +21.7%, validation +2.7%. Less money invested. |
| 2 | `config.yaml:28` | `buy_score: 0.4` to `0.6` | Pickier, 298 trades. Development +46.5%, Calmar 0.97. Validation only +2.0%. A good example of a setting that looks great on old data and then fades. |
| 3 | `config.yaml:19` | delete `, panic` from `active` | Four factors vote. Development +26.4%, validation -0.5%. |
| 4 | `config.yaml:55` | `multiplier: 1` to `2` | All costs double. Development +12.4%, validation -7.9%, with one pause. |
| 5 | `src/fivefold/decision.py:56` | swap the first two items, so strength comes before score: `return -strength if strength == strength else float("inf"), -score, stock` | Different stocks win when there are too many. Development +27.1%, validation -1.0%. |

If asked "so why not use buy score 0.6?", say: "Because I saw it after the freeze. Choosing it now would be cheating myself."

## 8. Things I must not claim

- That it beats the market or beats holding the stocks. It does not.
- That the small drawdown proves skill. Holding cash explains most of it.
- That all five factors work. Three of five did not help.
- That it passed the luck test. It did not.
- That it is "AI-powered trading". AI makes no decision.
- That losses are limited to 1% per trade, or 4% per month. Those are plans, not guarantees.
- That the unseen period can be used again. It is used up.
- That the rules never changed. The stop was changed once, before the freeze.
- That 2022-2023 was untouched before validation. The proofs already used 2016-2023 before the freeze.
- That it runs on Mac. It is written for Mac too, but was only tested on Windows.

## 9. Cheat sheet

| Unseen, Jan 2024 to 24 Dec 2026 | Fivefold | Same 10, held | Nifty 50 |
| --- | --- | --- | --- |
| Total return | +4.9% | +17.3% | +16.4% |
| Yearly return | +1.6% | +5.5% | +5.2% |
| Maximum drawdown | 9.6% | 18.8% | 15.8% |
| Calmar | 0.17 | 0.29 | 0.33 |

| Other numbers | |
| --- | --- |
| Development 2016-2021 | +22.3%, against +195.1% held |
| Validation 2022-2023 | +1.7%, against +39.3% held |
| Unseen trades, win rate | 167 trades, 40% |
| Average win and loss, unseen | ₹6,343 and -₹3,574 |
| Unseen costs | fees ₹57,761, slippage ₹22,499 |
| Money invested on average | 41% |
| Buy / sell level | +0.4 / -0.2 |
| Stop | 4 × ATR, or 1 × ATR after a +1.5% month |
| Limits | 5 stocks, 20% each, 1% risk, -4% month, -12% from peak |
| Luck test | beat 41.5% on Calmar, 5.9% on return, 96.6% on drawdown |
| Factors that helped | Delivery, Crowd Panic |

| Term | Meaning |
| --- | --- |
| Backtest | Replaying rules on old prices |
| Drawdown | Fall from the highest point so far |
| ATR | Average True Range: how much a stock usually moves in a day |
| Stop | A price at which we sell to limit the loss |
| Slippage | Getting a slightly worse price than expected |
| Overfitting | Rules that fit the past but not the future |
| Survivorship bias | Testing only on companies that did well enough to still be here |
