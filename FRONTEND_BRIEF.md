# Front-end brief: make the demo exciting

For the chat that builds the website (branch `ui`). The website is already good. This brief changes the **story**, not the design system. All data is on the branch `v4`.

## The problem, seen as a judge

- The first line is "No orders for the next open". Nothing happens in the first five seconds.
- The largest headline on Performance and Trust Centre is "V2 lost 2.0%". It is honest, but it is an old version, and it sells the failure instead of the product.
- Six screens and a V1/V2 switch explain our work, not the visitor's problem.
- The best screen, the Time Machine, is third in the menu.

## The one idea

> **"X-ray a stock before you buy it."** See what to do, what would prove it wrong, and how often it worked before.

V4 is the only version in the main story. V1 to V3 move into the Trust Centre as "How we got here".

## What to build, in this order

### 1. The opening: start inside a real moment (most important)

Open the demo in the Time Machine, on **ICICI Bank, 27 February 2020**, with the future covered.

- Headline: "27 February 2020. You own ICICI Bank at ₹494. What would you do?"
- Show the red dashed line: **"What proves it wrong: ₹486.35, only 1.6% below."**
- Button: **"Show me what happened"**. The covered part of the chart draws itself in about 1.5 seconds.
- The line breaks the next morning. A marker says: **"28 Feb: half sold at ₹480.84"**. The price keeps falling to **₹300.58** 20 sessions later, which is **-37%**.
- Then one calm line: "It did not predict the crash. It had a plan before the crash."

Data: `make_pages(end="2020-02-27", with_company=False)` in `src/fivefold/xray.py`. It never loads a later day and takes about half a second. The sale is in `reports/xray/moments.json`.

### 2. The other side, one click away (this is what makes people trust it)

A second button: **"Now show me when it was wrong"**. RELIANCE, 4 March 2022: the level is ₹1,015.00. Half was sold at ₹1,014.50, and the stock was 17% higher 20 sessions later.

Always show the totals next to these picked examples: "566 such sales since 2010. The stock was lower a month later in 44% of them. On average it was 1.6% higher."

### 3. The X-ray page: seven parts, one scroll

Follow `reports/xray/README.md`. Three things make it memorable:

- **Your money.** One field: "I want to invest ₹ ____". It changes the numbers live: rupees in this stock = amount × `place_wanted`, shares = rupees / close, and "If it touches ₹1,016.17 you are down about ₹ ____, and half is sold" = shares × (close - level). For ₹10,00,000 and SBIN: 82 shares, and about ₹6,218.
- **Every dot is a real week.** Draw `6_track_record.dots`: one dot per similar week, placed by its return in the next month, stacked like sand. Two thin lines mark the average of similar weeks and of ordinary weeks. Hover shows the date. For SBIN that is 154 dots. This picture explains odds better than any percentage.
- **"No clear edge" is a feature.** Show it as a calm, proud label, not as an error.

### 4. The home screen: ten films

Ten small charts in a grid, one per stock, from `index.json`: name, price, ADD / KEEP / REDUCE, and the distance to "what proves it wrong" as a small gauge. The headline is "Ten stocks. Two to add, eight to keep." It must be built from the data, not typed.

### 5. One results screen, one sentence

> "Falls less. Earns less. You choose."

₹10 lakh from 2010: V4 ₹41.3 lakh, holding the ten ₹96.5 lakh, Nifty 50 ₹48.7 lakh. Largest fall 2016-2023: 19.6% against 34.1%. Use a switch: "How much did it grow?" and "How bad did it get?". Data: `reports/v4_summary.json`, `reports/v4_daily_values.csv`, `reports/every_year_all_versions.csv`.

### 6. The sealed envelope

A small panel: "Prediction for the next open, saved on 28 December 2026 before the market opened", with the time and the fingerprint. Data: `forward/v4/`. It says: do not trust us, check us.

## Menu

X-ray (home) · Time Machine · Results · Trust. Put Factor Lab and V1 to V3 inside Trust.

## Rules we do not break

- No "guaranteed", "beats the market", "AI predicts" or "accurate". Every one of them is false here.
- Picked moments always stand next to the totals.
- V4 was designed after seeing all these years, and it passed 4 of 9 checks. The Results screen says so in one line.
- Keep on every page: the data date, and "A learning project, not investment advice".
- No number is typed into the page. Each one comes from a file.

## The 2-minute demo that goes with it

| Time | Click | Say |
| --- | --- | --- |
| 0:00 | Time Machine is open, ICICI Bank, 27 Feb 2020 | "It is 27 February 2020. You own ICICI Bank. Everything looks normal. Do you sell? Most people have no answer. Our X-ray does: if it touches 486, the idea is wrong." |
| 0:20 | "Show me what happened" | *Stay silent while the chart draws.* "Next morning it broke. Half was sold at 481. A month later the price was 301. It did not predict the crash. It had a plan before the crash." |
| 0:40 | "When it was wrong" | "And here it was wrong. It sold half of Reliance, and the stock went up 17 percent. We show both, because it is wrong more often than right: 56 percent of the time." |
| 0:55 | SBIN X-ray, type 10,00,000 | "Now today. State Bank of India, ten lakh rupees. What to do, how many shares, what proves it wrong, and what that would cost: about 6,200 rupees." |
| 1:15 | Scroll to the dots | "Every dot is a real week when SBIN looked like this. 154 of them. No clear edge, and it says so. No tip on WhatsApp ever tells you that." |
| 1:35 | Results | "Over 17 years it fell less than holding, and it earned less. You choose which one you can live with." |
| 1:48 | The sealed prediction | "And this was saved before today's market opened. You do not have to trust us. You can check. Thank you." |

Practise the silence at 0:20. It is the strongest moment of the demo.
