# Fivefold: design and AI log

By Anant Agrawal

## Design

Fivefold gives one clear order a day for each of ten large NSE stocks: buy, sell, hold or wait, with shares, stop loss, target, and the loss if the price falls to the stop loss. Only about half is sold there, so the rest can still lose more. It works on a website and on Telegram.

**How it decides.** Each stock starts with 9% of the capital. Five factors vote: Trend, Dip, Strength, Delivery and Volatility. Each vote adds or takes away 1%. Votes are equal, so there are no weights to tune. We decide after the last close of the week and trade at the next open, with Indian trading costs.

**Our own factor (bonus): Delivery.** NSE publishes how many shares really reached buyers' accounts. Yahoo Finance, our price source, does not include this. The idea: a price rise means more when buyers keep the shares, instead of selling the same day.

**Risk.** A stop loss (4 x ATR) sells half. One trade plans to lose at most 1%. After a 12% fall of the account, all holdings are cut to half and nothing is bought. The target is +1.5% a month, never forced.

**The unseen test.** The rules were written and frozen, then run once on ten other stocks, 2024-2026. Fivefold made +8.7% with a largest fall of 13.7%. Holding made +26.1% with 16.9%. It met 2 of the 4 checks written before. Over all our tests, the largest fall was smaller in 3 of 4.

**Did the factors help?** Only Volatility helped in all three periods, a little. Dip and Strength were mixed. Trend and Delivery cost a little. The overall limit cost return and did not make the falls smaller. Nothing was changed after seeing this.

**Limits.** It earns less than holding. An older version had already run on the ten other stocks. The market period is not new. All stocks were chosen today, so all of them survived. Slippage is a fixed guess.

**Left out, and why.** Options, futures and commodities: no free, reliable daily history. News and company numbers as votes: no free record of what was known on each past date, so they are only shown. Real orders: too risky, and not allowed. Page views of crash articles on Wikipedia: tested in older versions and dropped, because they gave no reliable help.

**Why AI does not decide.** An AI model has read about the past, so testing it on old dates would be unfair. Fixed rules can be tested and explained.

## AI log, short version

I used Claude (in Claude Code) as a coding and drafting assistant. It helped implement the code, write tests, and draft the documentation from my plan. The five-factor design, the trading rules, the risk limits and the choice of what to keep or reject were mine. The full list is in `AI_LOG.md`.

| It got wrong | What was done |
| --- | --- |
| Early rules sold everything at the stop loss | Measured on 17 years, replaced by selling half |
| Its best demo example hid that shares were bought back | Every case was counted again, and the claim was dropped |
| Its first websites were too technical | I rejected them. Rebuilt with plain orders |
| A missing Nifty value broke two pages | Fixed, and every page now has a test |
