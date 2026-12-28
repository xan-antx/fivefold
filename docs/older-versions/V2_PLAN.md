# V2: rules written down before running anything

Written on 28 December 2026, before any V2 version was run on any period.

**Open statement.** V1's result for 2024-2026 was already known when V2 was designed. No 2024-2026 number is used to choose anything here. But nobody can un-know a result, so 2024-2026 on the original 10 stocks can never be "unseen" again.

## The four versions

- **V1**: the frozen V1 rules.
- **A, weekly decisions**: decide after the last trading close of each week and trade at the next open. Stops, the monthly limits and the 12% pause stay daily.
- **B, separate jobs**: buy if factors 1 to 3 add up to +1 or more. Sell if they add up to -1 or less. Factors 4 and 5 only set the size of new buys: neither negative = full, one negative = half, both negative = no new buys.
- **A+B**: both.

Everything else stays as in V1. No other setting will be tried.

## Details fixed in advance

1. The last session of each week is listed in `data/calendar/week_ends.csv`. NSE publishes its holidays ahead of time, so this is not future price information. A day after the end of the list counts if it is a Friday.
2. "Half" means half the shares of the normal size, rounded down.
3. If too many stocks qualify, the V1 order stays: score, then relative strength, then the alphabet.
4. **Change C, interest on idle cash:** the RBI repo rate minus 1 percentage point, from `data/rates/repo_rate.csv`. It is added up in a separate pot, day by day, and is not used for trading. So trades are the same with and without it. It is applied to V1, V2 and every comparison, always shown separately, and never called skill. The Nifty comparison holds no cash, so it earns none.

## How the choice is made

1. Pick the version with the highest Calmar on development (2016-2021), without interest, among A, B and A+B.
2. Accept it only if it beats V1 on **both** Calmar and total return, in **both** development and validation (2022-2023), after costs and without interest.
3. If it fails any of these four checks, V1 stays, no fresh stocks are downloaded, and V2 is not run on 2024-2026.

## If accepted

Tests and leak checks must pass. The config is frozen, hashed and committed before any new stock data is downloaded. Then one run on 10 new stocks for 2024-2026, and one run on the original 10, labelled "second look, not unseen". No changes afterwards.
