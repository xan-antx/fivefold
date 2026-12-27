# Design and AI log

## Design

Fivefold is one Python pipeline: data → five factors → decision → risk rules → trades → report. Each factor votes +1, 0 or -1 on ten large NSE stocks. In **V2**, factors 1 to 3 choose the stock once a week, and factors 4 and 5 set the size of new buys. We decide after the close and trade at the next open, with Indian trading costs. Stops and loss limits work every day. Every setting is in a config file.

**How it was tested.** V1 was built on 2016-2021, checked on 2022-2023, frozen, and run once on 2024-2026. It was weak, so V2 was designed from 2016-2023 data only. The rule for accepting V2 was committed first. V1's 2024-2026 result was already known by then, so V2's main test uses ten new stocks.

**Result.** On the new stocks V2 lost 2.0%. Holding them made 26.1%. On the original ten, a second look and not unseen, V2 made 9.8%, V1 made 4.9%, and holding made 17.3%.

**Limits.** The new stocks share the same market period. All stocks were picked today, so all of them survived. Slippage is a fixed guess. Costs were larger than the profit before costs on the new stocks.

**Left out, and why.** Options, futures and commodities: no free, reliable daily history. News, analyst ratings and valuations: no free record of what was known on each past date. Short selling and real orders: more risk, and not allowed.

**Why AI does not decide.** An AI model has already read about the past, so testing it on old dates would be unfair. Fixed rules can be tested and explained. The "why" text comes from templates.

## AI log, short version

An AI assistant wrote the code, tests and documents from the student's plan and rules. The full list is in `AI_LOG.md`.

| It got wrong | What was done |
| --- | --- |
| A tight stop was carried into the next month | Found by re-reading, fixed before the freeze |
| "Rules followed: yes" was fixed text | Replaced by a real check of every trade |
| A missing 2015 file was read as "market closed" | A data check caught it, fixed before the fresh test |
| Dropping weak factors after seeing the results looked good | Rejected, because it would be fitting to the past |
