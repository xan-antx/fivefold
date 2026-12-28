# Demo script, 2 minutes

**Before recording:** run `.venv\Scripts\python run.py app` and open http://localhost:8700 in a window about 1440 pixels wide. Set Total capital to 1,00,000, remove all shares from My stocks, and switch Developer mode off. If the prices were updated, read the numbers from the screen.

| Time | Click | Say |
| --- | --- | --- |
| 0:00 | Today | "Most people buy shares on a tip. They do not know how many to buy, when to get out, or how much they can lose. Fivefold gives a clear order for ten large Indian stocks, every day." |
| 0:12 | Bharti Airtel | "Take Bharti Airtel. Buy 5 shares at about 1,940 rupees." |
| 0:18 | Point at the order box | "Stop loss 1,870. Target 2,079. Hold till about 7 January. With one lakh: if it falls to the stop loss, I lose 349 rupees. I then sell 3 of 5 shares. The other 2 can still lose more. At the target, I make 698." |
| 0:42 | Scroll to "Why this is good to buy" | "Why? The long-term trend is up, and the price has come down a little. It also tells me what to watch out for." |
| 0:50 | **Developer mode** | "Every stock starts with 9 percent. Then five agents vote: Trend, Dip, Strength, Delivery and Volatility. Here Trend and Dip vote yes, one percent each. Together: 11 percent of one lakh, so 5 shares. Each agent is a fixed rule." |
| 1:10 | Scroll to the unseen test | "We froze the rules. Then we ran them once on ten other stocks. They made 8.7 percent, with a largest fall of 13.7. Keeping those stocks made 26.1, with a fall of 16.9. So here it earned less and fell less." |
| 1:28 | Scroll to "Did each agent help?" | "We also switched off each agent, one by one. Only Volatility helped every time, a little." |
| 1:35 | Scroll up. **I bought this**, Save, then My stocks | "I bought it. My stocks shows my safety limit: if I lose 12 percent of my capital, it tells me to stop buying. And this is my goal for the month." |
| Later | Telegram, recorded by hand, before the last line | "And every evening the same orders come on Telegram. I write SBI, and it answers." |
| 1:46 | How it works, the table of tests | "Our aim is steady profits and smaller falls, not crazy profits. The falls were smaller in 3 of 4 tests. That is Fivefold. Thank you." |

## If a judge asks

| Question | Answer |
| --- | --- |
| Are the five agents AI? | "No. Each one is a fixed rule in the code. The same prices always give the same order, so we can test it." |
| Does it beat keeping the shares? | "No. 10 lakh in 2010 became 35 lakh, against 97 for keeping the ten stocks. The largest fall was 20 percent, against 34." |
| Where does "Hold till" come from? | "From the past. For every week since 2010 we measured how long it took to reach the target or the stop loss. The date is the middle case. The rules do not sell only because the date has passed." |
| Is 349 rupees the most you can lose? | "No. It is the loss if the price falls to the stop loss. I then sell 3 of 5 shares. The other 2 can still lose more." |
| Do the votes have timing skill? | "We found no proof of that. Copies with the votes on random dates did about as well or better." |
| Which agent helps most? | "Volatility. It added a little in all three periods. Dip and Strength were mixed. Trend and Delivery cost a little. We froze the rules before we saw this, so we did not change them." |
| How is the stop loss chosen? | "It is about four normal days of movement below the highest price since buying. It only moves up." |
| Which factor is your own? | "Delivery. NSE publishes how many shares buyers really took home. We think a price rise means more when buyers keep the shares. It did not add profit in the full system, and we show that." |
| Did the unseen test pass? | "Two of four checks. The fall was smaller, and no trade planned to lose more than 1 percent. But it earned too little, and the same stocks with some cash did better." |
| Were the ten other stocks really unseen? | "By these rules, yes. An older version had run on them once, and we wrote that down before the test." |
| Does the 12 percent limit help? | "Not in our tests. It sold after the fall and missed a part of the recovery. We keep it, because a person needs a point to stop." |
| What happens at the target? | "It is a suggestion for taking profit. Our backtest does not sell there." |
| Are the company numbers used? | "No. Sales, profit and news are for information. The order follows price rules." |
| Are the prices live? | "No, they are from the last market close. The orders are for the next day." |
| Is this allowed for real customers? | "Not yet. A public service with buy and sell calls needs SEBI registration. This is a student project for practice." |
