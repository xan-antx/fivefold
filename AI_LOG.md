# AI log

Project by Anant Agrawal.

I led this project and used Claude (in Claude Code) as a coding and drafting assistant. Working from my plan and rules, it helped implement the code, write tests, and draft the documentation. The idea, the five-factor design, the trading rules and the risk limits were my decisions, and so was what to keep, change or reject in each version. Only things that really happened are listed.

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
| Unseen years | The AI said that no unseen past data was left for the ten stocks. I asked about 2014 and 2015, and the AI saw that it was wrong. | The frozen V3 was run once on 2010-2015. It failed, and this is reported. |
| Forward test | The first run crashed, because a new account has no history yet. | Fixed with a test before the first prediction was written. |
| Reading the votes | The AI first measured that our votes were "backwards". The measure was partly unfair. | A stricter measure showed a coin flip for choosing stocks. Only the timing and Fear findings stayed. |
| V4 | It misses 5 of 9 checks written down first. | Reported, not tuned. |
| X-ray news | Yahoo gave news about Japan's SBI for State Bank of India. | A headline is shown only if it names the company. |
| X-ray wording | The text said "about as well" for 0.0% against +1.5%. | The sentence now shows both numbers. |
| Demo example | The AI proposed ICICI Bank before the 2020 crash: half was sold, and the price fell 37%. It had missed that part was bought back three days later. | Every case is now counted with all later transactions. The helpful share fell from 44% to 30%. The website lists each transaction. |
| Website | The first design looked like a standard dark dashboard. I rejected it, together with the version names and the words "honest" and "trust". | A formal site with one product, one volatility measure, and Methodology and Disclosures. |
| Second website | The formal research site was hard to understand: "weight", "risk level", "comparable weeks". I wanted plain orders with shares, stop loss and target. | Rebuilt as a trading screen, with a Telegram bot. History is one short page. |
| Developer mode | The panel stayed empty, because a missing Nifty value broke the data. No test opened that page. | Fixed. Every developer page now has a test, and a problem shows a clear message. |
| Website data | One missing Nifty value broke two pages, and the first test did not notice. | Fixed, and the test now reads the data as strictly as a browser. |
| Website checks | A second AI chat tested the site. It found a missing icon file, charts without a description for screen readers, and wide tables that the keyboard could not scroll on a phone. | Fixed, with tests. The risk label was also printed under the price line, and is now on top. |
| Two websites | Two AI chats built a website at the same time. | The formal one was kept. The Factor Lab and a dark theme were added to it. |
| Dashboard | A new V1 against V2 screen was drafted. | Dropped at my request. The website in `website/` replaced the dashboard. |
| Final rules | The AI had built three factors and no overall limit, but the brief asks for five factors and a limit. It noticed this only when it compared the project with the brief. | Five equal votes, a 12% limit and an unseen test, all written down before the first run. |
| Overall limit | The test showed that the 12% limit did not make the largest fall smaller: 17.3% with it, 15.0% without it in 2010-2015. | Reported in Developer mode and in the backtest report. Not changed. |
| Unseen test | The AI's four checks were only half met: +8.7% against +26.1% for holding. | Reported. Run once, no rule changed. |
| Loss shown to the user | The AI wrote "You could lose ₹349". But only about half is sold at the stop loss, so the real loss can be larger. I asked for a correction. | It now says "Loss if it falls to the stop loss", and how many shares are kept and can still lose more. |
| Month target | A holding without a purchase date was counted from the start of the month, so a new holding showed a loss it never had. | The website asks for the date. Without a date, the profit counts from the price paid. |
| Safety limit in My stocks | The first version counted only shares still owned. After selling at a loss, the loss disappeared and the app would have said buy again. Found by trying it in the browser. | Sold shares now count, on the website and in the bot, with tests. |
| Demo video | Used AI tools to help edit the demo video and generate the voiceover. The first versions used a standard Windows voice and the old website. | I asked for a deep male voice, subtitles, zooms and a simpler script. Made again from the new website, and every spoken number was checked against it. |
