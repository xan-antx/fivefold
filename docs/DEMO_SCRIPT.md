# Demo script, 2 minutes 36 seconds

This is the text of `demo/fivefold_demo.mp4`. The voice is made by a computer. The numbers use prices of 24 December 2026 and a capital of ₹1,00,000. The program is in `tools/demo_video/`.

| Time | On the screen | The voice says |
| --- | --- | --- |
| 0:00 | Opening: forwarded tips, three questions, then Fivefold | "Many people buy shares on a tip. But a tip never tells you when to get out. Fivefold does. Every day, it gives you one clear plan for ten big Indian stocks." |
| 0:10 | **Today**: the counts, then the list | "This is today's page. Four stocks to buy, and six to wait for. No long reports. Just one word for each stock: buy, sell, hold, or wait." |
| 0:19 | **Bharti Airtel**: the order, the loss, the profit | "Let's open Bharti Airtel. With one lakh rupees, the order is: buy five shares. If the price falls to the stop loss, you lose ₹349. You then sell three of the five shares. The other two can still lose more. If it reaches the target, you make ₹698." |
| 0:37 | The chart, then Why this decision? | "The chart shows the same plan. Green is the way up. Red is the way down. And it tells you why: what looks good, and what to watch out for." |
| 0:46 | **I bought this**, then **My stocks**: the safety limit | "Bought it? Just tell Fivefold, and it keeps watch. If you lose 12% of your money, it tells you to stop buying." |
| 0:53 | **Telegram**: the phone | "And every evening, the same orders can come to your phone." |
| 0:57 | **Developer mode, Five agents** | "So, how does it decide? Let's open Developer mode, and look inside. Five simple rules look at each stock. We call them agents. Is the long trend up? Is the price a little lower than usual? Is it stronger than the market? Are buyers really keeping the shares? And is the market nervous? Every stock starts with 9% of your money. Each vote adds or takes away 1%. Here, two agents say yes. So it is 11%. That is five shares." |
| 1:27 | The Delivery agent | "The Delivery agent is our own idea. It uses stock exchange data to see if buyers keep their shares, or sell them the same day. These are fixed rules, not AI. So you can check every step." |
| 1:38 | **Factor Lab**: switch the stop loss off | "In the Factor Lab, you can switch a rule off, and test all ten stocks again. Without the stop loss, the profit is higher. But the largest fall is deeper too." |
| 1:48 | **Backtest**: the chart and four numbers | "We tested the rules on almost 17 years of real prices, with all costs. ₹10 lakh became ₹34.6 lakh. Just keeping the shares made more: ₹96.5 lakh. But their largest fall was 34%. Ours was 20%." |
| 2:05 | **Unseen test**: return, largest fall, the four checks | "Then came the real exam. We locked the rules, and ran them once, on ten stocks they had never seen. They made 8.7%. Keeping those stocks made 26.1%, but with a bigger fall. We passed two of our four checks. And we changed nothing afterwards." |
| 2:21 | Closing | "So Fivefold is not about crazy profits. Our aim is steady profits and smaller falls. In three of our four tests, the falls were smaller. Fivefold. One clear plan, every day. Thank you." |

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
