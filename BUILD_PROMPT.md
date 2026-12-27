# Fivefold: full build instructions

You are building the whole project in one go, mostly unattended. Read `FIVEFOLD_PLAN.md` first. It says what we are building. This file gives the exact rules. If the two differ, this file wins. If some work already exists in the folder, check it and continue from there.

## 1. How to work

- Do not stop to ask questions. Pick the simplest sensible option, write it in `PROGRESS.md` under "Decisions I made", and continue.
- Work through the phases in order. After each phase: run all tests, fix failures, commit to git, update `PROGRESS.md` (done, next, problems). If the session is cut off, read `PROGRESS.md` and resume.
- If something fails after three honest attempts, use the fallback, record it, and move on.
- Stop and wait only if the whole project cannot continue, for example if stock price data cannot be downloaded at all.
- At 11:00 AM IST on 28 December 2026, stop adding features and go to Phase 7, whatever is unfinished.
- Do not push, publish, deploy, send messages, or use real money. Never put secrets in the repo.
- If a website refuses or blocks a request, do not work around it. Use the fallback.

**Honesty rules**
- Never invent a number, result, test pass or AI log entry. Every number in a report must come from a generated file.
- Bad results are fine. Hidden bad results are not. Never weaken a test to make it pass.
- `AI_LOG.md` holds only things that really happened.

**Code rules**
- Python 3.11+, pandas, numpy, pyyaml, yfinance, requests, streamlit, plotly, pytest.
- Must run on Windows and Mac. One entry point: `python run.py pull | check | test | backtest | proofs | final | report | today | app | all`. `all` works offline from saved data and never repeats the unseen test.
- Small modules in `src/fivefold/`, one job each: data, indicators, factors, decision, risk, costs, engine, metrics, proofs, explain, report. Every setting lives in `config.yaml`.
- A student must be able to explain every line aloud. Prefer plain functions and clear names. Short comments say why, not what.
- No future data: no `shift(-n)`, no centred windows, no backfill, no whole-history averages.

## 2. Exact rules

**Universe:** RELIANCE, HDFCBANK, ICICIBANK, SBIN, INFY, TCS, ITC, HINDUNILVR, LT, BHARTIARTL on NSE. Long only, at most 5 held.

**Dates:** warm-up 2015; development 2016-2021; validation 2022-2023; unseen 2024-01-01 to 2026-12-24. Each period starts with 10,00,000 rupees and no holdings. Indicators may use earlier data.

**Factors.** Each votes +1, 0 or -1. Missing data votes 0 and says "missing".

1. Trend with volume: +1 if close > EMA200, EMA50 > EMA200, and 10-day volume balance > 0. -1 if all three are the opposite. Else 0. A +1 becomes 0 if RSI(14, Wilder) > 70. Volume balance = sum(sign of daily price change x volume) / sum(volume).
2. Relative strength: 126-session return minus the Nifty 50's. +1 above +5 points, -1 below -5 points.
3. Delivery conviction: 5-day average delivery % divided by its 60-day average. If the ratio is at least 1.10: +1 if the price rose over those 5 days, -1 if it fell. Else 0. Fallback if the data fails: S&P 500 vs its 50-day EMA, +1 if more than 1% above, -1 if more than 1% below.
4. Fear: India VIX percentile over the past 252 sessions. +1 below 30%, -1 above 80%.
5. Crowd Panic: log(1 + total daily views) of six Wikipedia pages, as a z-score against the previous 60 days. -1 if z >= 2, +1 if z <= 0. For a decision on day t, use views only up to day t-2.

**Decision:** score = average of the five votes. Buy if score >= 0.4 and factors 1 to 3 add up to at least +1. Sell if score <= -0.2. Otherwise hold, or stay out. If too many qualify: highest score first, then higher relative strength, then alphabetical. Decide after the close, trade at the next open.

**Size:** the smallest of: 1% of equity / (2 x ATR14), 20% of equity / price, and available cash / price including costs. Whole shares only. Zero shares is a refusal.

**Stop:** 2 x ATR14 below the highest close since entry (below entry at first). It never moves down. Use only the stop known before the day starts. If the day's low touches it, fill at the lower of stop and open, less slippage. After a stop-out, wait 5 sessions before buying that stock again.

**Limits**
- Month up 1.5%: stops tighten to 1 x ATR for the rest of the month.
- Month down 4%: no new buys for the rest of the month.
- 12% below peak: sell everything at the next open and pause. Resume after the Nifty has closed above its 200-day EMA for 20 sessions in a row. On resuming, this limit restarts from current equity (otherwise it would trigger again at once). Reports must still show the true maximum drawdown from the all-time peak.
- Yearly target +18%, reported only.

**Costs per trade in stocks:** STT 0.1% on buy and sell; stamp duty 0.015% on buy; exchange fee 0.003% per side; brokerage 20 rupees per order; GST 18% on brokerage and exchange fee; slippage 0.05% per side. Idle cash earns nothing.

**Compare with:** (a) buying the same 10 stocks equally and holding, with the same costs, and (b) the Nifty 50. Main measures, chosen in advance: maximum drawdown and Calmar ratio (yearly return / maximum drawdown). Always show plain return too, even if we lose.

## 3. Phases

**Phase 0: Setup and data.** Git, venv, config, CLAUDE.md, tests.
- Test delivery data first, 45-minute limit. Source: NSE daily files, e.g. `https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv`; older dates may need NSE's MTO delivery files. Verify URLs and formats. Try one trading day each in 2015, 2018, 2021, 2024 and 2026 before downloading everything. Download politely, with caching and resume.
- Then yfinance (10 stocks, ^NSEI, ^INDIAVIX, ^GSPC) from 2015-01-01, adjusted for splits and dividends, and Wikimedia daily pageviews from 2015-07-01 (en.wikipedia, user traffic, proper User-Agent): Stock_market_crash, Recession, Financial_crisis, Bear_market, NIFTY_50, BSE_SENSEX.
- Save CSVs and a manifest with source, time, rows and SHA-256.
- Check dates, gaps, price consistency, volumes, VIX range, delivery range, and every one-day move above 15%. Look closely at the RELIANCE 2023 and ITC 2025 demergers for fake crashes. Correct a proven data error only with a documented adjustment.
- `load_dataset(end_date)` returns only rows up to and including that date.

**Phase 1: Factors.** Indicators and five factor functions, each returning vote, raw value and a plain-English reason. Hand-worked tests at every threshold. Report how often each factor votes +1, 0 and -1, and how much they overlap.

**Phase 2: Engine.** Decision, risk, costs, daily loop, metrics, trade log. Test next-open fills, gaps through stops, costs, cash never negative, position limits, every risk limit and resuming after a pause. Rebuilding final equity from the trade log must match within 1 rupee. Run on development data.

**Phase 3: Proofs, on 2016-2023 only.**
1. Factor removal: drop each factor, average the other four, rerun. With factor 1, 2 or 3 removed, the own-signal rule uses the remaining stock votes.
2. Leak test: cut the data at 30 random dates, and separately scramble later data. Earlier decisions must not change.
3. Luck test: 1,000 random strategies with the same number of trades and similar holding times, position limits and costs. Show our percentile.
4. Costs x2 and x3, and fills one day late.
5. Refused trades: what would have happened.
6. Data and trade-log checks.

**Phase 4: Freeze and final test.** You may try at most 3 alternative settings on development data, and only for a clear reason such as almost no trades. Log every one, including failures. Check the choice once on validation. Until this phase, never compute any return or performance for 2024 onwards.
- Continue only if every test and the leak test pass.
- Copy config to `config_frozen.yaml`, save its SHA-256, commit "freeze". Then run `final` once on the unseen period, save results with the hash and commit id, and commit.
- The command must refuse to run again. Never change the strategy because of this result. If a genuine bug is found later, keep the first result, fix it, rerun, and report both.

**Phase 5: Dashboard (Streamlit).** Clean, readable, four tabs:
1. Decision: a card per stock (stock, action, entry, stop, target = entry + 2 x risk, size, why, and the vote breakdown). Any past date, with the future hidden until "Reveal". For a losing trade, "What went wrong?" shows whether rules were followed, planned vs actual loss, and which factors had disagreed.
2. Backtest: growth vs both comparisons, monthly and yearly profit and loss against targets, drawdown, win rate, costs, trade log. Development, validation and unseen clearly separated.
3. Factor Lab: switch factors off and change thresholds on 2016-2023 only, labelled "experiment".
4. Proof: results of all six proofs, passes and failures.

"Why" text comes from templates using real values. No API key needed. Start the app and check every tab loads without errors.

**Phase 6: Extras, only if everything above works.** In order: `today`, which saves fresh data in `data/live/` and never touches `data/raw/`; then a Telegram sender that is off by default, reads its token from environment variables, and has a dry-run mode. Do not send anything. Then stop.

**Phase 7: Clean-up and reports.** Test the README steps in a fresh copy of the repo with a new venv. Remove dead code. Then write the documents below.

## 4. Documents to write

Use short sentences and simple words. Explain every finance or coding term the first time.

**`BUILD_REPORT.md`**, for me, read first:
1. The result in five lines, good or bad.
2. Table of every phase: done as planned / changed / partly done / failed / skipped.
3. What went to plan.
4. What was improvised, why, and what effect it has.
5. What could not be done, and why.
6. What failed or looks weak, including poor results, factors that did not help, and data problems.
7. Results table: development, validation and unseen, vs both comparisons.
8. What I must check or do myself, most important first.

**`DEFENSE_GUIDE.md`**, to prepare me for a 15-minute live interview:
1. The project in 30 seconds and in 2 minutes, written to be spoken.
2. The full flow from data to trade, in plain words.
3. For each factor: what it is, why we chose it, its rule, a real example from our data, its weakness, and whether the test showed it helped.
4. One real winning trade and one real losing trade, step by step with actual numbers.
5. Each code file: its job in two lines, and the 3 to 5 functions I must know.
6. 25 likely questions with short honest answers, including: why these factors, why these 10 stocks, survivorship bias, how we avoid seeing the future, why we lost to buy-and-hold (if so), why AI does not decide, and what AI got wrong.
7. Five small live changes to practise, with exact file, line, command and expected effect. Actually try each one, then undo it.
8. Things I must not claim.
9. A one-page cheat sheet of key numbers and terms.

**`BACKTEST_REPORT.md`**: profit by month and year, win rate, largest drawdown, results against every target, costs, comparisons, proofs.

**`DESIGN_AND_AI_LOG.md`**: at most one page. Design, limits, what we left out and why, and the real AI log: used for what, got what wrong, what was changed or rejected.

**`README.md`**: setup, commands, results, limits. **`DEMO_SCRIPT.md`**: a 2-minute spoken script using real results.

## 5. Final message to me

When finished, reply in under 250 words: is it ready to submit, the main result, the three biggest problems, what I must do next, and which file to open first.
