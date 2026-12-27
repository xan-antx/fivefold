# Design and AI log

## Design

Fivefold is one Python pipeline: data → five factors → score → risk rules → trades → report → dashboard. Each factor votes +1, 0 or -1 on ten large NSE stocks. The average vote gives buy, hold, sell or stay out. We decide after the close and trade at the next open, with Indian trading costs. Every setting is in one file, `config.yaml`. The rules were built on 2016-2021, checked on 2022-2023, frozen in git, and run once on 2024-2026.

**Result on unseen data:** +4.9% with a largest fall of 9.6%. Holding the same stocks: +17.3% and 18.8%. It was calmer, but not better.

**Limits.** The ten stocks were picked today, so all of them survived. Slippage is a fixed guess. Costs matter a lot: with triple costs the strategy loses money. Three of the five factors did not help in 2016-2023.

**Left out, and why.** Options, futures and commodities: no free, reliable daily history. News, analyst ratings and valuations: no free record of what was known on each past date, so they would leak the future. Short selling and real orders: more risk, and not allowed.

**Why AI does not decide.** An AI model has already read about the past, so testing it on old dates would be unfair. Fixed rules can be tested and explained. The "why" text comes from templates.

## AI log

An AI assistant (Claude, in Claude Code) wrote the code, tests and documents from the student's plan and exact rules.

| Used for | What it got wrong, or what we found | What was changed or rejected |
| --- | --- | --- |
| Data download | Yahoo had empty prices for 9 stocks on 18 Mar 2025 and an invented day on 15 Jan 2026. NSE also sent the file of the day before for that holiday. | Repairs from NSE prices, saved in `corrections.csv`. The date inside each NSE file is now checked. |
| Tests | One expected cost was worked out wrongly by the AI: 735 instead of 691 rupees. | The sum was redone by hand and is now written in the test. The engine was right. |
| Engine | The tightened stop of a good month was still used on the first morning of the next month. All tests had passed. | Found by re-reading the code before the freeze. Fixed, tested, and the experiments were run again. |
| Settings | The starting 2 × ATR stop lost about 95% of the profit before costs to costs. | Three alternatives were written down first, then run on 2016-2021 only. The 4 × ATR stop was chosen. |
| Factor removal | Dropping Relative strength or Fear looked much better. | Rejected. It was learned from the same data, so it would be fitting to the past. |
| "What went wrong?" text | The AI wrote "Rules followed: yes" as fixed text. | Rejected. Each trade is now really checked against prices and votes. |
| Proof page | It marked the refused-trades proof as passed, although one blocked group did better than our trades. | The rule for passing is now stricter, and the group is named. |
