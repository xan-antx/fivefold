# AI log

An AI assistant (Claude, in Claude Code) wrote the code, tests and documents from the student's plan and exact rules. The student decided the idea, the rules, the V2 changes, the acceptance rule and the new stocks. Only things that really happened are listed.

## Version 1

| Used for | What it got wrong, or what was found | What was changed or rejected |
| --- | --- | --- |
| Data download | Yahoo had empty prices for 9 stocks on 18 Mar 2025 and an invented day on 15 Jan 2026. NSE sent the price file of the day before for that holiday. | Repairs from NSE prices, saved in `corrections.csv`. The date inside each NSE file is checked. |
| Tests | The AI worked out one expected cost wrongly: 735 instead of 691 rupees. | Redone by hand and written into the test. The engine was right. |
| Engine | The tightened stop of a good month was still used on the first morning of the next month. All tests had passed. | Found by re-reading the code before the freeze. Fixed, tested, and the experiments were run again. |
| Settings | The first 2 × ATR stop lost about 95% of the profit before costs to costs. | Three alternatives were written down first, then run on 2016-2021 only. |
| Factor removal | Dropping Relative strength or Fear looked much better. | Rejected, because it was learned from the same data. |
| "What went wrong?" text | The AI wrote "Rules followed: yes" as fixed text. | Rejected. Each trade is now really checked. |
| Proof page | It marked the refused-trades proof as passed although one blocked group did better than our trades. | The rule for passing is stricter now. |

## Version 2

| Used for | What it got wrong, or what was found | What was changed or rejected |
| --- | --- | --- |
| Finding out why V1 is weak | The first exit table labelled some stops wrongly: buys made with a tight stop were counted as normal first stops. | Each stop was rebuilt day by day without the engine. All 425 matched, and the labels were corrected. |
| Repo rate history | The AI did not know about the rate rises of October and December 2026. | Two web tables were compared and agree from 2016 on. RBI pages confirm the level in February and December 2026. |
| Comparison code | The first run of the four versions crashed in the reporting part, before any result was saved. | Fixed. No rule was touched. |
| New stock data | The repair code read a missing NSE file for 12 Aug 2015 as "market closed" and dropped a real trading day for all ten stocks. | A data check showed it. Fixed with a test, after the freeze but before the fresh test ran. The strategy code and frozen config did not change. |
| An extra idea, "relative strength only ranks" | It was suggested after the fresh test had already run. | Not tried, because the result was known by then. |
| Dashboard | A new V1 against V2 screen was drafted. | Dropped at the student's request. The dashboard is being rebuilt separately. |

## Website

| Used for | What it got wrong, or what was found | What was changed or rejected |
| --- | --- | --- |
| Design suggestions from the UI/UX Pro Max skill | It suggested a green accent, glowing text and fonts loaded from Google. | Rejected. Green means gain only, and the site must work offline. |
| First version of the screens | Digits in the first font looked like a typewriter, vote labels touched, and one stop line joined two different trades. | Found by looking at screenshots. A second font for numbers, new spacing, one line per trade. |
| Stock charts | A change to the stop lines broke the stock page completely. | Found by the next screenshot run and fixed. |
| Time Machine | The first trading day of 2016 crashed, and one extra day slipped in after pressing Pause. | Found by clicking through it with a script. Both fixed. |
| Trust Centre | It left out that V2 beat only 23.5% of random strategies in 2022-2023. | Found by comparing with the guides. Added. |
