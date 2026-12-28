# Fivefold: Final Plan (Overview)

Dumroo Hackathon 2026, Problem 1. Deadline 28 Dec 2026, 7:00 PM IST.

Updated on 28 Dec 2026 for version 2 (V2). V2 decides once a week. Factors 1 to 3 choose the stock, and factors 4 and 5 set the size. See `V2_PLAN.md` and `BUILD_REPORT.md`.

## The idea in one line

Fivefold tells a person which of 10 large NSE stocks to hold, at what entry, with what stop and target, and why. It also shows ten years of evidence for how that exact rule would have done.

## Who it is for and what they get

A retail investor who wants to stop trading on tips and gut feel. They get one card per stock. New buys are decided once a week. This is a real card, made by V2 with data up to 30 April 2026 only:

| Field | Example |
| --- | --- |
| Stock | RELIANCE |
| Action | BUY / HOLD / SELL / STAY OUT |
| Entry | Next open (about ₹1,425) |
| Stop loss | ₹1,291 (4 × the stock's average daily range below entry) |
| Target | ₹1,693 (twice the risk, for reference; the stop trails up so winners can run) |
| Size | 40 shares on an account of ₹10.95 lakh. This is half the normal size, because market fear is high. Hitting the stop loses about ₹5,360, or 0.5% |
| Why | "It beat the Nifty by 6.1 points over 6 months. Delivery is 1.30 times normal while the price rose 6.5%: buyers are keeping shares. The stock's own three votes add up to +2. One of the two market votes is negative, so we buy half the normal size." |

## Why we look at old data

There are two reasons.

1. **The brief requires it.** It asks for a backtest on historical data, with trading costs and some data kept unseen until the final test. Backtest quality is 25 of the 100 points.
2. **It is why the card can be trusted.** Anyone can print "BUY RELIANCE". Fivefold shows what the same rule would have done from 2016 to 2026, including the losing years. A demo date like "2021" is only there to prove the system decides without seeing the future.

The person uses today's card. The history is the proof behind it.

## Product and market

**NSE stocks (cash segment), long only.** The universe is 10 large, liquid Nifty 50 stocks from different sectors: RELIANCE, HDFCBANK, ICICIBANK, SBIN, INFY, TCS, ITC, HINDUNILVR, LT, BHARTIARTL. At most 5 are held at once.

The brief says "one product and one market", and lists stocks, options, futures and forex as products. Our product is stocks and our market is NSE. A single ETF met the rule, but it is not a useful tool for a person, so we moved to stocks.

| Option | Why not |
| --- | --- |
| One ETF only | Allowed, but it answers only "in or out of the market", not "which stock" |
| Options | Ten years of daily option-chain prices are not freely available; pricing them is a project on its own |
| Futures | Needs rollover between monthly contracts and margin modelling; no clean free daily history for NSE futures |
| MCX commodities | No clean free daily history, and our market-level factors (India VIX, Nifty attention) don't apply |

There is one honest weakness. The 10 stocks were chosen today, so they all survived to 2026 (survivorship bias). We disclose this, and we compare against buying and holding the same 10 stocks equally, so the bias inflates both sides. That way the comparison measures the timing rules, not the stock picks.

## The five factors (each votes +1, 0 or −1)

| # | Factor | Level | Rule (starting values) |
| --- | --- | --- | --- |
| 1 | Trend with volume | Each stock | +1 if price is above its 200-day average, the 50-day is above the 200-day, and 10-day volume favours up days. −1 if all three point down. Otherwise 0. A +1 is cancelled if RSI is above 70 |
| 2 | Relative strength | Each stock | 6-month return minus the Nifty 50's. +1 if ahead by more than 5 points, −1 if behind by more than 5 |
| 3 | Delivery conviction | Each stock | Share of traded volume actually taken into demat accounts, 5-day average vs 60-day average. If it is at least 10% higher than usual: +1 when the price rose over those 5 days, −1 when it fell. Otherwise 0 |
| 4 | Fear | Whole market | India VIX vs its past year. +1 in the calmest 30% of days, −1 in the most fearful 20% |
| 5 | Crowd Panic (our own) | Whole market | Wikipedia daily views of pages like "Stock market crash". −1 on an unusual spike, +1 when attention is at or below normal |

Factors 1 to 3 choose **which** stocks to hold. Factors 4 and 5 help decide **whether** to be in the market at all. Each factor is tested by removing it and rerunning the backtest. The cut-offs are our design choices, set before the unseen test.

**Data check first:** delivery data comes from NSE's daily files, not yfinance. If ten years for the 10 stocks cannot be downloaded within 45 minutes, factor 3 is replaced by the US market factor (S&P 500 vs its 50-day average).

## Company snapshot (context on the card, never a vote)

Valuation, shareholding pattern, latest results, analyst view and today's headlines can sit beside the card, each with its source and date. They do not vote because we have no free record of what each one said on every past date.

## How a decision is made

- **When:** after the last trading close of each week. Stops and loss limits work every day.
- **Which stock:** add up factors 1 to 3. **Buy** at +1 or more. **Sell** at −1 or less, or when the stop is hit.
- **How much:** factors 4 and 5 set the size of new buys. Neither negative = full size, one negative = half, both negative = no new buys. A calm market can never cause a buy by itself.
- If more than 5 stocks qualify, the highest average of all five votes wins.
- Trade at the next open. No future data can leak in.
- Version 1 was different: it decided every day, bought at an average vote of +0.4 or more, and sold at −0.2 or less.
- AI writes the plain-English "why" from the numbers. It never makes the decision.

## Targets and limits

| Rule | Value | What happens |
| --- | --- | --- |
| Monthly profit target | +1.5% | Once hit, stops tighten for the rest of the month to lock gains |
| Yearly profit target | +18% (12 × 1.5%, not compounded) | Reported as hit or missed each year |
| Max loss per trade | 1% of capital | Planned through position size and stop loss; an overnight gap can lose more, and every such case is reported |
| Monthly loss limit | −4% | No new buys for the rest of that month |
| Overall loss limit | −12% from the peak | Sell everything and pause until the trend recovers |
| Max per stock | 20% of capital | No single stock can dominate |

Real Indian trading costs are included on every trade: brokerage, STT, stamp duty, exchange fees, GST and slippage.

## How we prove it works (or doesn't)

1. **Locked unseen test.** Rules are built on 2016–2023, frozen in git, then run once on 2024–2026. We report whatever comes out.
2. **Factor removal.** Each factor is switched off in turn to show whether it helped.
3. **Leak test.** Decisions are recomputed with future data cut off; they must not change.
4. **Luck test.** We compare against 1,000 random strategies with the same amount of trading.
5. **Cost stress.** Doubled and tripled costs.
6. **Refused-trades log.** What happened to trades the risk rules blocked.

## What the judge sees

- **Dashboard, 4 tabs:** Decision (today's cards, plus any past date with the future hidden), Backtest (returns by month and year vs buy-and-hold, drawdown, trade log), Factor Lab (switch factors off and rerun), Proof (the six tests).
- **One command** runs everything offline from saved data. No API key needed.
- **Extra, if time allows:** a Telegram bot sends the cards at 9:20 AM, a stop-loss check at 1:30 PM and a day summary at 3:45 PM.

## How it is built

One Python pipeline, not a multi-agent system: data → five factors → decision → risk rules → trades → report → dashboard. It uses Streamlit for the dashboard and pytest for tests, with every setting in one config file. That keeps the 15-minute live change to one line.

## Left out, and why

- Options, futures, MCX: no reliable free history (see above).
- News sentiment as a factor: no dated daily archive for ten years, and an AI scoring old news already knows what happened next. Today's headlines appear on the dashboard as context only.
- US market as a factor: it often moves differently from India, so it is only the backup for factor 3.
- Analyst ratings, price targets, valuations and shareholding as factors: no free dated history, so today's values would leak the future into old decisions.
- Chart patterns: no agreed definition, too few cases to test.
- Short selling, leverage, live trading: the rules forbid real money, and these add risk without adding points.

## Timeline

| By | Done |
| --- | --- |
| 5:00 AM | Data, factors, engine, backtest, proofs, frozen unseen test. Submittable from here |
| 12:00 PM | Dashboard and plain-English explanations |
| 2:45 PM | README, one-page design doc with AI log, 2-minute demo video |
| 4:30 PM | Submitted; then rehearse the live round |
