# Defence guide

For a 15-minute live interview. Read it aloud once. Every number comes from a file in `results/` or `reports/`.

**Learn sections 0 and 0a first.** They describe the app as it is now. Later sections describe older versions, and are only for questions about how the project grew.

## 0. The product in 30 seconds

> "Fivefold tells you every day what to do with ten large Indian stocks: buy, sell, hold or wait. It says how many shares for your money, the stop loss, the target, how much you lose if it falls to the stop loss, and how much you make at the target. You see it on a website, and it comes to you on Telegram every evening. Our aim is steady profits and smaller falls, not crazy profits. The falls were smaller in 3 of 4 tests."

| Word | Meaning |
| --- | --- |
| Stop loss | The price at which you sell half, to limit the loss |
| Target | A suggestion for taking profit, twice as far away as the stop loss |
| Hold till | The middle time it took in the past to reach the target or the stop loss. It is a guide, not a rule |
| Wait | The stock fell through its stop loss. Buy only when a week ends above it |

## 0a. The final rules

Every stock starts with 9% of the capital. Five factors vote. In the app they are called agents. Each vote adds or takes away 1%.

| Factor | +1 | -1 | Did it help? Points of return in 2010-15, 2016-23, 2024-26 |
| --- | --- | --- | --- |
| Trend | Price > EMA 200 and EMA 50 > EMA 200 | Both the opposite | No: -4.5, -0.5, -1.6 |
| Dip | Price < EMA 50 while Trend is +1 | never | Mixed: +0.4, +1.7, -2.8 |
| Strength | 6-month return 5 points above the Nifty | 5 points below | Mixed: +1.6, -7.0, -1.1 |
| Delivery | At least 1.10 times normal while the price rose | The same while it fell | No: -1.6, -0.9, -0.2 |
| Volatility | India VIX in its highest 20% of the year | never | Yes, a little: +1.4, +1.6, +0.2 |

**Safety rules.** The stop loss is 4 x ATR below the highest close. If it is touched, half is sold. One trade plans to lose at most 1%. If the account falls 12% from its highest value, every holding is cut to half and nothing is bought, until the Nifty has closed above its EMA 200 for 20 sessions in a row. The profit target is +1.5% a month. In the app, a person's own limit is a loss of 12% of their capital.

**The unseen test.** The rules were frozen in commit `d76e3c2`. Then they ran once on ten other stocks, January 2024 to 24 December 2026.

| | Return | Largest fall |
| --- | --- | --- |
| Fivefold | +8.7% | 13.7% |
| The same ten stocks, held | +26.1% | 16.9% |
| Nifty 50 | +16.4% | 15.8% |

| Question | Short answer |
| --- | --- |
| Does it beat holding? | No. It earned less in every test. The largest fall was smaller in 3 of 4 tests, the unseen test included |
| Is ₹349 the most I can lose on Bharti Airtel? | No. It is the loss if the price falls to the stop loss. You then sell 3 of 5 shares. The other 2 can still lose more |
| Did the unseen test pass? | 2 of 4 checks. Smaller fall: yes. No planned loss above 1%: yes. At least 60% of the return of holding: no. Better than the same stocks with the same share of cash: no |
| Was it really unseen? | These rules had never run on these stocks. An older version had, so I knew that holding them made about 26%. I wrote that down before the test |
| Why keep factors that did not help? | The rules were frozen before I saw this. Changing them now would be fitting to the past |
| Did the overall limit help? | No. It cost return, and the largest fall was not smaller. It sells after the fall and misses a part of the recovery. But a limit protects a person from much worse cases than those in our data |
| Why is the largest fall above 12%? | Half of the shares stay after the limit is hit, and prices can fall further |
| Is it luck or skill? | Copies with the votes on random dates did about as well. On the unseen stocks we beat 56% of them. We would need 95% |
| How many months reached the target? | 26 of 72, 43 of 96, 11 of 36, and 15 of 36 on the unseen stocks |
| What do costs do? | With double costs, 2016-2023 falls from +137% to +118% |
| Then what is the value? | A person knows the number of shares, the exit and the possible loss before buying. And we show what the rules cannot do |

**Functions to know:** `votes_of` and `build_signals` in `final.py`, `run_v4` in `v4.py` (the engine), `one_order` and `safety_limits` in `orders.py`, `agents` in `details.py`, `reply_to` in `telegram.py`.

**Live changes to practise.** Do them in a copy of the folder, because `config_final.yaml` is frozen.

| Change | Where |
| --- | --- |
| Suggest a closer target | `website/settings.yaml`, `target_times_risk` from 2 to 1.5. Then restart the app. No copy needed |
| Let each vote count 2% | `config_final.yaml`, `one_vote` from 0.01 to 0.02 |
| A stricter overall limit | `config_final.yaml`, `overall_fall` from 0.12 to 0.08 |

## 0c. How we got here

> "I built four older versions. The first ones sold everything at a stop loss and kept half of the money in cash, so they earned little. Version 4 owned all ten stocks and sold only half. The final rules keep that, with five equal votes and an overall limit."

₹10 lakh from 2010 became ₹41 lakh with version 4 and ₹35 lakh with the final rules. Version 4 was better on these years, but it had only three factors and no overall limit.

## 0b. V3 in one minute

> "My second version swung a lot, so I asked how much was luck. I ran the same rules, but decided on a different weekday each time. The result for 2016 to 2021 moved from 26% to 46%. The best day was Friday, the day I had used. So part of my good result was luck.
>
> I fixed the causes for my ten stocks. Every stock has its own place, so there is no contest. The trend vote uses only two averages. Relative strength no longer votes. And stops do not tighten after a good month. In 2016 to 2021 the swing fell from 19 points to under 6, and costs almost halved.
>
> Then I tested it on six years it had never seen, 2010 to 2015. It made 3%, while holding the same stocks made 115%. On 2024 to 2026 it lost 1.1%. So it only looked good on the years I used to build it. That is overfitting, and my own test caught it. I changed nothing afterwards. Instead I froze it and started a forward test: every evening it writes its predictions to a dated file before the market opens."

**V3 rules:** once a week, add Trend and Delivery. Buy at +1 or more, sell at -1 or less. Fear and Crowd Panic set the size. At most 10 stocks, 10% each. The stop stays 4 × ATR below the highest close.

**If asked "why should we trust it?"** say: "Do not trust the profit. Trust the method. It told me again and again that my idea was not good enough."

**If asked "did you test on years before you built it?"** say: "Yes, 2010 to 2015, once, with the plan written first. It beat only 0.1% of random strategies on Calmar. I show that result."

**If asked "why did it fail there?"** say: "Only one trade in three won. It bought after a rise and was stopped out in the next dip. And it paused three times and missed part of the recovery."

**Never say:** "V3 protects you in bad times" (its largest fall in 2010-2015 was 20.4%, more than holding), "V3 predicts prices", "V3 beats holding", or "V2 made 9.8%" without adding "with another weekday the middle result was 1.8%".

The rest of this guide describes V1 and V2. The factors, engine, costs and questions stay valid.

## 1. The project, spoken

**In 30 seconds**

> "Fivefold gives one clear card for each of ten large NSE stocks: buy, hold, sell or stay out, with the entry, the stop, the size and the reason. I tested the rules on ten years of data. My first version was weak, so I found out why and built a second one. It looked better on the old data. Then I tested it once on ten stocks it had never seen, and it lost 2%, while holding those stocks made 26%. So the rule does not work well enough, and I can show you exactly how I know."

**In 2 minutes**

> "Many small investors buy on tips. I wanted a tool that gives a clear rule and also shows the evidence for that rule, good or bad.
>
> Five factors vote. Three are about the stock: is it in an uptrend with volume, is it beating the Nifty, and are buyers really taking delivery. Two are about the market: is India VIX, the fear index, high, and are people suddenly reading crash pages on Wikipedia. That last one is my own idea.
>
> Version 1 made 4.9% on unseen data, while holding the same stocks made 17.3%. I looked for the reason using 2016 to 2023 only. It traded its account about 15 times a year, costs took half of the profit, and 57% of the money sat in cash.
>
> So I wrote down two changes and the rule for judging them before I ran anything. Decide once a week instead of daily. And let the three stock factors choose, while the two market factors only set the size. Version 2 beat version 1 in both test periods, so by my rule it was accepted.
>
> Then came the real exam. I froze it, downloaded ten new stocks, and ran it once. It lost 2.0%. Holding those stocks made 26.1%. On my original ten stocks it made 9.8%, but I had already seen that period, so I do not count it as proof.
>
> What I am proud of is the test. It cannot see the future, it includes costs, and it stopped me from believing my own idea."

## 2. The full flow, from data to trade

1. **Data.** Prices come from Yahoo Finance, delivery numbers from NSE, page views from Wikipedia. They are saved as CSV files.
2. **Loading.** `load_dataset(end_date)` drops every row after the date. The rest of the program cannot see later days.
3. **Factors.** Each of the five functions gives a vote (+1, 0 or -1), a number and a sentence.
4. **Decision day.** V2 decides after the last trading close of each week. V1 decided every day.
5. **Choosing.** Add the votes of factors 1 to 3. Buy at +1 or more. Sell at -1 or less.
6. **Size.** Count the negative votes of factors 4 and 5. None means a full-size buy, one means half, two means no new buys.
7. **Limits, checked every day.** At most 5 stocks. No buying after a bad month, during a pause, or within 5 sessions of a stop-out.
8. **Next open.** Sales first, then buys.
9. **During each day.** If the low touches the stop, we sell.
10. **After each close.** The account is valued and the stops move up.

## 3. The five factors

**EMA** is an average price that gives recent days more weight. **RSI** is a 0 to 100 score of how fast a price rose lately. "Helped" means that Calmar was lower without the factor in 2016-2023. Calmar is yearly return divided by the largest fall.

### Trend with volume
- **What:** is the stock going up, with more volume on the up days?
- **Why chosen:** trends often last for months, and volume shows that many people take part.
- **Rule:** +1 if price > 200-day EMA, 50-day EMA > 200-day EMA, and the 10-day volume balance > 0. -1 if all three are the opposite. A +1 is cancelled if RSI is above 70.
- **Real example:** TITAN, 16 Jan 2026. Price 14.4% above its 200-day average. Vote +1. The trade then lost money.
- **Weakness:** it is slow. It says "up" near the top.
- **Did it help?** V1: no. V2: yes, a little (0.56 with it, 0.54 without it).

### Relative strength
- **What:** did the stock beat the Nifty over 126 sessions, about 6 months?
- **Why chosen:** winners often keep winning for some months. This is called momentum.
- **Rule:** +1 if ahead by more than 5 points, -1 if behind by more than 5.
- **Real example:** SUNPHARMA, 28 Jun 2024. It was 10.6 points ahead. Vote +1. This became our best trade on the new stocks.
- **Weakness:** it overlaps with Trend. Their votes have a correlation of 0.38, the highest of all pairs.
- **Did it help?** V1: no, it hurt the most. V2: yes, it helped the most (0.56 with it, 0.23 without it). A factor that flips like this is not reliable proof.

### Delivery conviction
- **What:** the share of traded volume that buyers really took into their demat account, instead of selling the same day.
- **Why chosen:** it is special to India, free, and shows real buying.
- **Rule:** the 5-day average divided by the 60-day average. If at least 1.10: +1 if the price rose, -1 if it fell.
- **Real example:** RELIANCE, 30 Apr 2026. Delivery was 1.30 times normal while the price rose 6.5%. Vote +1.
- **Weakness:** it is silent 81% of the time.
- **Did it help?** V1: yes. V2: yes, a little (0.56 with it, 0.51 without it).

### Fear
- **What:** India VIX shows how much movement option traders expect. We rank today against the past 252 sessions.
- **Why chosen:** big falls often come when fear is already high.
- **Rule:** +1 below the 30% rank, -1 above the 80% rank. In V2 only the -1 matters: it halves the size of new buys.
- **Real example:** 13 Mar 2020. VIX was at its highest of the year. Vote -1.
- **Weakness:** it can keep us small in the fast recovery after a crash.
- **Did it help?** V1: no. V2: yes, a little (0.56 with it, 0.54 without it).

### Crowd Panic (our own idea)
- **What:** daily views of six Wikipedia pages such as "Stock market crash".
- **Why chosen:** worried people read. It is free and has daily history since 2015.
- **Rule:** compare with the 60 days before, using a z-score (how many standard deviations above normal). -1 at 2 or more, +1 at 0 or less. We use views only up to two days before, because the counts are published late.
- **Real example, good:** 13 Mar 2020. The z-score was +2.7, in the Covid crash.
- **Real example, bad:** 1 Aug 2022. The z-score was +3.0. Views had peaked on 29 July 2022, when the page "Recession" was in the US news. India was not in a crash.
- **Weakness:** the pages are English and read worldwide. It has no data before about 20 August 2016.
- **Did it help?** V1: yes, a little. V2: no, but it was close (0.56 with it, 0.57 without it).

## 4. Two real trades, from the fresh V2 test

### A winner: SUNPHARMA, +₹32,786
1. **Friday 28 Jun 2024, after the close.** Strength +1, Trend 0, Delivery 0. The stock's own votes add up to +1, just enough. No market vote is negative, so full size.
2. **Size.** ATR (the usual daily move) was ₹29.67. The stop distance is 4 × 29.67 = ₹118.68. 1% of ₹10,04,663 is ₹10,047. That buys 84 shares.
3. **Monday 1 Jul, at the open.** Bought at ₹1,489.17. First stop ₹1,370.48. Planned loss ₹9,969.
4. **The price rose for three months.** The highest close was ₹1,913.20. The stop followed it up to ₹1,884.69. By then it was only 1 × ATR below, because the month had reached +1.5%.
5. **1 Oct.** The stock opened at ₹1,889.78 and fell to the stop. After slippage we got ₹1,883.75.
6. **Result.** 84 × (1,883.75 - 1,489.17) = ₹33,145. Minus fees of ₹359. Profit ₹32,786, or +26.2%.

### A loser: TITAN, -₹10,708
1. **Friday 16 Jan 2026, after the close.** Trend +1 and strength +1, so +2. Both market votes were +1. It looked very good.
2. **Size.** ATR ₹69.31, stop distance ₹277.24. 1% of ₹10,36,372 is ₹10,364. That is 37 shares.
3. **Monday 19 Jan, at the open.** Bought at ₹4,154.15. First stop ₹3,876.91. Planned loss ₹10,258.
4. **29 Jan.** The stock opened at ₹3,947.85 and fell to the stop. After slippage we got ₹3,874.97.
5. **Result.** -₹10,708, or 1.03% of the account. The extra ₹450 over the plan is costs.
6. **Lesson.** The rules were followed. Good votes are not a promise.

## 5. The code files

All are in `src/fivefold/`.

| File | Its job | Functions to know |
| --- | --- | --- |
| `config.py` | Reads the config files. Makes changed copies for experiments. | `load_config`, `changed` |
| `download.py` | Downloads raw data. Repairs empty Yahoo bars with NSE prices. | `pull`, `pull_fresh`, `parse_mto`, `find_corrections` |
| `data.py` | Loads the CSV files up to a date. Checks their quality. | `load_dataset`, `read_until`, `check_data` |
| `indicators.py` | The standard formulas. Each uses only past rows. | `ema`, `rsi`, `atr`, `percentile`, `z_score` |
| `factors.py` | The five factors. Each gives votes, numbers and sentences. | `trend`, `strength`, `delivery`, `fear`, `panic` |
| `decision.py` | Turns votes into buy and sell wishes. V2's weekly days and sizes live here. | `build_signals`, `wants_buy`, `wants_sell`, `week_end_days`, `size_from_market` |
| `risk.py` | Position size, stops, and the monthly and 12% limits. | `position_size`, `raise_stop`, `AccountLimits.update`, `why_no_buying` |
| `costs.py` | Indian taxes, fees and slippage. | `buy_price`, `buy_fees`, `sell_fees` |
| `engine.py` | Walks through history day by day. Also buy-and-hold and the Nifty. | `run_backtest`, `fill_stop`, `close_position`, `buy_and_hold` |
| `interest.py` | Interest on idle cash, kept apart from trading. | `yearly_rate`, `interest_pot` |
| `metrics.py` | Return, drawdown, Calmar, win rate, targets. | `drawdown`, `curve_metrics`, `trade_metrics` |
| `v2.py` | Runs V1, A, B and A+B, and applies the written acceptance rule. | `version_config`, `choose`, `compare_run`, `final_runs` |
| `proofs.py` | The six proofs, for V1 and V2. | `factor_removal`, `leak_check_one_day`, `random_schedule`, `check_trade_log` |
| `explain.py` | The cards and the "why" text, from templates. | `make_card`, `why_v2`, `broken_rules`, `what_went_wrong` |
| `pipeline.py` | Joins all steps for one period. Saves the results. | `run_period`, `save_run` |
| `report.py`, `report_v2.py`, `export.py` | Write `BACKTEST_REPORT.md` and the files in `reports/`. | `write_report`, `v2_sections`, `export_all` |
| `final.py` | **The rules of the app**, the factor test and the unseen test. | `votes_of`, `build_signals`, `unseen_test` |
| `v4.py`, `xray.py` | The engine of the final rules, and the data of each stock page. | `run_v4`, `track_record` |
| `orders.py`, `details.py` | One person's orders and safety limits. The reasons, the agents and the backtest in Developer mode. | `one_order`, `safety_limits`, `agents` |
| `lab.py` | The Factor Lab in Developer mode. It runs the rules again with some switched off, on 2016 to 2023 only. It saves nothing and changes no order. | `replay`, `experiment` |
| `website/server.py` | The website. It uses only Python's own web server. | `today`, `answer` |
| `live.py`, `telegram.py` | Fresh prices and dated predictions. The Telegram bot. | `refresh_and_predict`, `reply_to` |

**Learn `final.py` and `orders.py` first. They hold what the website shows.**

## 6. 25 questions about V1 and V2

1. **Does it make money?** Not reliably. On ten new stocks V2 lost 2.0% in three years, after costs. I would not use it with real money.
2. **Then why submit V2?** It passed the rule I wrote down in advance, and it has the harder and more honest exam. V1 was never tested on new stocks, so I cannot say V1 is better there.
3. **Why was V1 weak?** It turned its account over about 15 times a year. In 2016-2023 costs took ₹2,41,956 of ₹4,87,095. On average 57% of the money was in cash while the stocks rose a lot.
4. **What exactly did you change in V2?** Two things. Decide once a week. And let factors 1 to 3 choose the stock, while factors 4 and 5 only set the size.
5. **How did you choose V2 fairly?** I wrote the four versions and the rule in `V2_PLAN.md` and committed it before running them. The best Calmar on 2016-2021 was picked. It then had to beat V1 on Calmar and return in both periods. It passed all four checks.
6. **You already knew the 2024-2026 result of V1. Is that not cheating?** It is a real limit, and I say it openly. No 2024-2026 number was used to choose. That is why the main test uses ten new stocks, and why the original ten are called "second look, not unseen".
7. **Is the fresh test perfect?** No. The stocks are new, but the market period is the same.
8. **Why did V2 fail on the new stocks?** Before costs it made only ₹36,303, and costs were ₹56,225. Forty-eight trades hit the wide stop and lost ₹2,71,856 together. TATASTEEL, ULTRACEMCO and TITAN lost the most.
9. **Was there a warning sign?** Yes. In 2022-2023 V2 beat only 23.5% of random strategies on Calmar. Its win over V1 there was small: +4.2% against +1.7%.
10. **Is the small drawdown real skill?** Not on the new stocks. If you hold the same stocks with only 38% of the money, you get +9.8% with a 7.1% drawdown. That beats V2 on both.
11. **What is the interest on cash?** The RBI repo rate minus 1 point, with dated history. With it, V2 made +8.0% on the new stocks. But that gain is from the bank, not from my rules, so I never count it as skill.
12. **Why these five factors?** I wanted different kinds of information: price, comparison, real buying, fear, and public attention. Each has free daily history, so it can be tested fairly.
13. **Did all factors help?** In V2, four of five, but some only a little. In V1, only two. Relative strength was the worst in V1 and the best in V2. So the evidence for any single factor is thin.
14. **Why these 10 stocks?** They are large, easy to trade, and from different sectors. The ten new ones are the same kind, and were named before their data was downloaded.
15. **What is survivorship bias here?** I chose companies that are large today. Companies that failed are missing, so old results look better. I compare with holding the same stocks, because that has the same bias.
16. **How do you avoid seeing the future?** The loader drops later rows. We decide after the close and trade at the next open. And the leak test cuts or scrambles the future on 30 random dates and checks that no earlier decision changes.
17. **How do you know it is the last trading day of the week?** NSE publishes its holidays ahead of time. The list is saved in `data/calendar/`. No price is used.
18. **Why a 4 × ATR stop?** The first rule was 2 × ATR, and costs ate about 95% of the profit before costs. I wrote down three alternatives, ran them on 2016-2021 only, and took the best Calmar.
19. **What costs are included?** STT 0.1% on both sides, stamp duty 0.015% on buys, exchange fee 0.003%, ₹20 brokerage per order, 18% GST on the last two, and 0.05% slippage. **Slippage** is the small difference between the expected and the real price.
20. **What if costs are higher?** In 2016-2023 V2 makes +49.0% with normal costs, +26.9% with double and +6.6% with triple. V1 lost money with triple costs.
21. **What did the luck test show?** V2 beat 95.1% of random strategies on Calmar in 2016-2021, where it was chosen. On the new stocks it beat only 12.9%. So I cannot claim skill.
22. **Can you lose more than 1% on a trade?** Yes. It happened 7 times on the new stocks, at worst 1.04%, because of costs.
23. **Why does AI not decide?** An AI model has read about the past, so testing it on old dates would be cheating. Fixed rules can be tested and explained. The "why" text comes from templates, so no AI runs inside the product.
24. **What did AI do, and what did it get wrong?** The idea, the five-factor design and the risk rules are mine. I used Claude as a coding assistant: it helped implement the code, write tests, and draft the documentation from my rules, so I could build, test and reject several versions within 24 hours. My job was to direct it and question what it gave me. It said no unseen years were left to test. I asked about earlier years, and that test failed the rules I had then, so they were rebuilt. I also rejected its first two websites. It made plain mistakes too: it read a missing NSE file from 2015 as "the market was closed" and dropped a real day. A data check caught that before the test ran. Every case is in `AI_LOG.md`.
25. **What would you do next?** In 2016-2023, V1's buys made while the stop was tight lost ₹66,689, and the rest made ₹3,11,828. So that rule is my first suspect. Another idea is to let relative strength only rank the stocks. Both ideas come from old data, so they need new, untouched data before I believe them.

## 7. Live changes to practise with V1

All six were really run in copies of the project. `config.yaml` still holds the V1 rules, so the normal result is V1: development +22.3%, Calmar 0.36, 372 trades; validation +1.7%.

Command for all:

```powershell
.venv\Scripts\python run.py backtest
```

Undo for all:

```powershell
git restore config.yaml src results
```

| # | File and line | Change | What happened |
| --- | --- | --- | --- |
| 1 | `config.yaml`, new line after 30 | add `  weekly: true` | One line turns on change A. 259 trades instead of 372. Development +31.8%, validation +1.4%. |
| 2 | `config.yaml:28` | `buy_score: 0.4` to `0.6` | Pickier, 298 trades. Development +46.5%, validation only +2.0%. A good example of a setting that looks great on old data and then fades. |
| 3 | `config.yaml:34` | `max_positions: 5` to `3` | 225 trades. Development +21.7%, validation +2.7%. |
| 4 | `config.yaml:55` | `multiplier: 1` to `2` | All costs double. Development +12.4%, validation -7.9%, with one pause. |
| 5 | `src/fivefold/decision.py:84` | put strength before score: `return -strength if strength == strength else float("inf"), -score, stock` | Different stocks win when there are too many. Development +27.1%, validation -1.0%. |
| 6 | `config.yaml`, new lines after 30 | add `  weekly: true`, `  separate_jobs: true`, `  sell_own_votes: -1`, `  sizes: [1.0, 0.5, 0.0]` | This is V2. Development +45.6%, validation +4.2%. |

Keep the two spaces at the start of each new line.

## 8. Things I must not claim

- That it beats the market or beats holding the stocks. It does not.
- That V2 is proven better than V1. It won on data we had already used, and lost money on new stocks.
- That +9.8% on the original ten is an unseen result. It is a second look.
- That the fresh test is fully independent. The market period is the same.
- That interest on cash is trading skill.
- That the small drawdown proves skill.
- That it passed the luck test on new data. It did not.
- That it is "AI-powered trading". AI makes no decision.
- That losses are limited to 1% per trade, or 4% per month. Those are plans, not guarantees.
- That it runs on Mac. It was only tested on Windows.

## 9. Cheat sheet for V1 and V2

Without interest:

| 2024 to 24 Dec 2026 | Return | Largest fall | Calmar |
| --- | --- | --- | --- |
| **V2, ten new stocks (main test)** | **-2.0%** | **9.4%** | **-0.07** |
| Those ten stocks, held | +26.1% | 16.9% | 0.48 |
| Those stocks, same cash share as V2 | +9.8% | 7.1% | 0.45 |
| V2, original ten (second look) | +9.8% | 9.3% | 0.34 |
| V1, original ten (unseen at the time) | +4.9% | 9.6% | 0.17 |
| Original ten, held | +17.3% | 18.8% | 0.29 |
| Nifty 50 | +16.4% | 15.8% | 0.33 |

| Earlier periods | V1 | V2 | Same stocks, held |
| --- | --- | --- | --- |
| 2016-2021 return and Calmar | +22.3%, 0.36 | +45.6%, 0.80 | +195.1%, 0.58 |
| 2022-2023 return and Calmar | +1.7%, 0.10 | +4.2%, 0.26 | +39.3%, 1.43 |

| Other numbers | |
| --- | --- |
| With interest: V2 new stocks, V2 second look, V1 | +8.0%, +21.1%, +14.6% |
| Fresh test: trades, win rate, invested | 148, 38%, 38% |
| V2 rule | own votes +1 buy, -1 sell; market votes set full, half or none |
| Stop | 4 × ATR, or 1 × ATR after a +1.5% month |
| Limits | 5 stocks, 20% each, 1% risk, -4% month, -12% from peak |
| Luck test on new stocks, Calmar | beat 12.9% of random strategies |

| Term | Meaning |
| --- | --- |
| Backtest | Replaying rules on old prices |
| Drawdown | Fall from the highest point so far |
| ATR | Average True Range: how much a stock usually moves in a day |
| Stop | A price at which we sell to limit the loss |
| Slippage | Getting a slightly worse price than expected |
| Overfitting | Rules that fit the past but not the future |
| Survivorship bias | Testing only on companies that did well enough to still be here |
