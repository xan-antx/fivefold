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
| V2 result | The AI first reported V2 as better on old data. Running the same rules on other weekdays showed that a good part was Friday luck. | Documents corrected. V3 is judged by the middle and worst weekday, not by one lucky day. |
| V3 | It passed all 8 checks on 2016-2023 and then lost 1.1% on 2024-2026. | Not tuned further, because that would only fit the past. A forward test was started instead. |
| Unseen years | The AI said that no unseen past data was left for the ten stocks. The student asked about 2014 and 2015, and the AI saw that it was wrong. | The frozen V3 was run once on 2010-2015. It failed, and this is reported. |
| Forward test | The first run crashed, because a new account has no history yet. | Fixed with a test before the first prediction was written. |
| Reading the votes | The AI first measured that our votes were "backwards". The measure was partly unfair. | A stricter measure showed a coin flip for choosing stocks. Only the timing and Fear findings stayed. |
| V4 | It misses 5 of 9 checks written down first. | Reported, not tuned. |
| X-ray news | Yahoo gave news about Japan's SBI for State Bank of India. | A headline is shown only if it names the company. |
| X-ray wording | The text said "about as well" for 0.0% against +1.5%. | The sentence now shows both numbers. |
| Dashboard | A new V1 against V2 screen was drafted. | Dropped at the student's request. The dashboard is being rebuilt separately. |

## Website

| Used for | What it got wrong, or what was found | What was changed or rejected |
| --- | --- | --- |
| Design suggestions from the UI/UX Pro Max skill | It suggested a green accent, glowing text and fonts loaded from Google. | Rejected. Green means gain only, and the site must work offline. |
| First version of the screens | Digits in the first font looked like a typewriter, vote labels touched, and one stop line joined two different trades. | Found by looking at screenshots. A second font for numbers, new spacing, one line per trade. |
| Stock charts | A change to the stop lines broke the stock page completely. | Found by the next screenshot run and fixed. |
| Time Machine | The first trading day of 2016 crashed, and one extra day slipped in after pressing Pause. | Found by clicking through it with a script. Both fixed. |
| Trust Centre | It left out that V2 beat only 23.5% of random strategies in 2022-2023. | Found by comparing with the guides. Added. |
| Website for V4 | The big number said +1.5% and the sentence under it +1.4%, because a rounded number was rounded again. | Found by looking at the page. The site now shows the exact number, and a test compares both. |
| Factor Lab | It said that holding made +281.9% in 2016-2023. The right number is +282.3%. | It measured from the first evening, not from the starting money. Fixed, with a test. |
| Time Machine for V4 | It said "It rose" about a stock that fell 45% in the three months shown. | The headline now uses the same three months as the chart. |
| Trade log | A name used twice in the code broke the trade log of V1 to V3. | A script that clicks through the site found it. Fixed. |
