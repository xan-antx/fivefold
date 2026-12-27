# Demo script, 2 minutes

**Before recording:** run `.venv\Scripts\python run.py app` and open http://localhost:8700 in a window about 1440 pixels wide. Set Total capital to 1,00,000, remove all shares from My stocks, and switch Developer mode off. If the prices were updated, read the numbers from the screen.

| Time | Click | Say |
| --- | --- | --- |
| 0:00 | Today | "Most people buy shares on a tip. They do not know how many to buy, when to get out, or how much they can lose. Fivefold gives one clear order for ten large Indian stocks, every day." |
| 0:12 | Bharti Airtel | "Let us open Bharti Airtel. Here is the chart with EMA 20 and EMA 50. And here is the order: buy 5 shares at about 1,940 rupees." |
| 0:24 | Point at the order box | "Stop loss 1,870. Target 2,080. Hold till about 7 January. With one lakh, I could lose 349 rupees or make 698. I know that before I buy." |
| 0:38 | Scroll to "Why this is good to buy" | "Why? The long-term trend is up, and the price has come down a little. Sales and profit are growing. And it also tells me what to watch out for." |
| 0:52 | **Developer mode** | "Now let us look inside. Five agents made this order. The Portfolio agent starts with 9 percent. The Trend agent sees a dip in a rising trend and adds 2. Delivery and Volatility change nothing. The Risk agent checks the stop loss. Together: 11 percent of one lakh, so 5 shares. Each agent is a fixed rule, so you can check every step." |
| 1:15 | Scroll to the backtest | "We tested the same rules on 17 years, with all costs. The largest fall was 20 percent, against 34 for just keeping the stocks. It also earned less, and we show that." |
| 1:32 | Scroll up. **I bought this**, Save, then My stocks | "I bought it. Now it is in My stocks, with my profit, my stop loss and what to do today." |
| 1:44 | Telegram | "And every evening the same orders come on Telegram. I write SBI, and it answers." |
| 1:54 | Stay | "You know your loss before you buy. That is Fivefold. Thank you." |

## If a judge asks

| Question | Answer |
| --- | --- |
| Are the five agents AI? | "No. Each one is a fixed rule in the code. The same prices always give the same order, so we can test it." |
| Does it beat keeping the shares? | "No. 10 lakh in 2010 became 41 lakh, against 97 for keeping the ten stocks. But the largest fall was 20 percent, against 34." |
| Where does "Hold till" come from? | "From the past. For every week since 2010 we measured how long it took to reach the target or the stop loss. The date is the middle case. The rules do not sell only because the date has passed." |
| Which agent helps most? | "Trend and Volatility added a little in all three periods. Delivery cost a little. The Risk agent costs return, but it makes the falls smaller." |
| How is the stop loss chosen? | "It is about four normal days of movement below the highest price since buying. It only moves up." |
| What happens at the target? | "It is a suggestion for taking profit. Our backtest does not sell there." |
| Are the company numbers used? | "No. Sales, profit and news are for information. The order follows price rules." |
| Are the prices live? | "No, they are from the last market close. The orders are for the next day." |
| Is this allowed for real customers? | "Not yet. A public service with buy and sell calls needs SEBI registration. This is a student project for practice." |
