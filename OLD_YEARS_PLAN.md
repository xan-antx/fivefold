# The 2010-2015 test: rules written down before downloading the data

Written on 28 December 2026. The student asked for one run and no rule changes.

1. **What is tested:** the frozen V3, `config_v3_frozen.yaml`, on the original ten stocks from 2010-01-01 to 2015-12-31. Starting money, costs and all rules stay the same.
2. **Why it is a real test:** no result before 2016 was ever calculated in this project. 2015 was used only to warm up the averages. V3 was chosen on 2016-2023.
3. **It runs once**, with the Friday decision that is frozen. The command refuses a second run. No rule changes afterwards, whatever comes out.
4. **Main measures:** total return and Calmar, without interest on cash. They are compared with the same ten stocks held, the same stocks with V3's average cash share, the Nifty 50, and 1,000 random strategies. Results with interest are shown apart.
5. **What we will say:** V3 is supported by this test only if it beats the same stocks with the same cash share on Calmar **and** beats at least 95% of the random strategies on Calmar.

## Limits known in advance

- Crowd Panic cannot vote: Wikipedia data starts in July 2015, and one page in 2016. A missing vote is 0, so it never cuts the size.
- The ten stocks were chosen today, knowing that they did well later (survivorship bias). Holding them has the same bias.
- The time runs backwards: the rules were built on later years. Markets were different before 2016.
- Today's costs are used for the old years.
- The student and the AI both know in general how markets moved in 2010-2015. No result of this rule was known.

## Outcome, added after the run

Both conditions failed. V3 is not supported. The numbers are in `BACKTEST_REPORT.md` and `V3_REPORT.md`. No rule was changed.
