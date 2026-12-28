# Fivefold

By Anant Agrawal, for the Dumroo Hackathon 2026, Problem 1.

**The aim is steady profits and smaller falls, not crazy profits.** The largest fall was smaller in 3 of 4 tests.

Fivefold gives one simple order a day for each of ten large Indian stocks: buy, sell, hold or wait. It says how many shares, when to get out, how much you lose if the price falls to the stop loss, and how much you make at the target. You can read the orders on a website, or get them on Telegram every evening.

> **BUY Bharti Airtel.** 5 shares at about ₹1,940. Stop loss ₹1,870. Target ₹2,080. Loss if it falls to the stop loss: ₹349. You then sell 3 of 5 shares. The other 2 can still lose more. Profit if it reaches the target: ₹698.

![The order for one stock](docs/images/order.png)

This is a student project for practice, not investment advice. No one can promise a profit. In every test these rules made money after costs, and earned less than just keeping the stocks.

## For the judges

| Asked for | Where |
| --- | --- |
| Working code with setup | [Setup](#setup) below, then [Use it](#use-it) |
| Backtest report | [BACKTEST_REPORT.md](BACKTEST_REPORT.md) |
| Short demo | [demo/fivefold_demo.mp4](demo/fivefold_demo.mp4), 2 minutes 36 seconds |
| One page: design, limits, what was left out, AI log | [DESIGN_AND_AI_LOG.md](DESIGN_AND_AI_LOG.md), full list in [AI_LOG.md](AI_LOG.md) |
| The whole project in simple words | [PROJECT_REPORT.pdf](PROJECT_REPORT.pdf) |
| The rules, written before the final test | [FINAL_RULES.md](FINAL_RULES.md) |

**Our own factor (bonus):** Delivery. It uses NSE's daily files to see if buyers really keep their shares.

## Use it

```powershell
.venv\Scripts\python run.py app
```

opens the website at http://localhost:8700. It fetches newer prices in the background.

```powershell
.venv\Scripts\python run.py today
```

prints today's orders.

Open a stock to see its chart, the order, the reasons and the company numbers. The **Developer mode** button on that page shows the five agents behind the order, the unseen test, the backtest, and the **Factor Lab**: switch a rule off and see what would have happened from 2016 to 2023. **My stocks** shows your safety limit and your target for the month.

![Developer mode shows every vote](docs/images/developer-mode.png)

### Telegram

1. In Telegram, open **@BotFather**, write `/newbot`, and choose a name. You get a secret token. Never put it in a file here.
2. In PowerShell, start the bot and paste the token when it asks:

```powershell
.venv\Scripts\python run.py bot
```

3. Open your bot in Telegram and write `start`. It sends the orders at 7:30 PM on market days, and answers `today`, `SBI`, `capital 200000`, `bought SBI 8 1092` and `sold SBI 8 1100`.

## Results

After all costs, without interest on cash. *Largest fall* is the fall from the highest point so far.

| Test | Fivefold | Largest fall | Same ten stocks, held | Largest fall | Same stocks, same share of cash | Largest fall |
| --- | --- | --- | --- | --- | --- | --- |
| **Unseen: ten other stocks, 2024-2026, run once** | **+8.7%** | **13.7%** | +26.1% | 16.9% | +18.9% | 12.8% |
| The app's stocks, 2010-2015 | +34.2% | 17.3% | +115.3% | 17.2% | +82.8% | 13.2% |
| The app's stocks, 2016-2023 | +137.2% | 18.5% | +282.3% | 34.1% | +214.9% | 29.5% |
| The app's stocks, 2024-2026 | +8.7% | 13.6% | +17.3% | 18.8% | +11.2% | 13.2% |

*Same stocks, same share of cash* means: keep the ten stocks, but leave as much money in cash as Fivefold did on average. It earned more in all four tests, and its largest fall was smaller than ours in three of them.

**The luck test found no proof of timing skill:** copies of our rules with the votes on random dates did about as well or better.

The rules were frozen before the unseen test. It met 2 of the 4 checks written down before. An older version had already run on those ten stocks, and we say so in [FINAL_RULES.md](FINAL_RULES.md). The app's own stocks were studied before, so those rows are not proof.

Profit by month, win rate, targets, costs, and whether each factor helped: [BACKTEST_REPORT.md](BACKTEST_REPORT.md). The same numbers are CSV files in [reports/](reports/README.md).

## Setup

You need Python 3.11 or newer.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py all
.venv\Scripts\python run.py app
```

Mac:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py all
.venv/bin/python run.py app
```

`all` works offline from the saved data. `app` opens the website at http://localhost:8700.

## Commands

| Command | What it does |
| --- | --- |
| `python run.py rules` | The final rules on the ten stocks, with the factor test and the leak test |
| `python run.py unseen-test` | The unseen test. It has been run and refuses to run again |
| `python run.py pull` | Downloads all raw data again (about 10 minutes the first time) |
| `python run.py check` | Looks for errors in the saved data |
| `python run.py test` | Runs the automatic tests |
| `python run.py backtest` | Runs V1 on development and validation |
| `python run.py proofs` | Runs the six proofs for V1 on 2016-2023 |
| `python run.py v2` | Compares V1 with the three V2 versions and applies the acceptance rule |
| `python run.py v2-proofs` | Runs the six proofs for V2 |
| `python run.py v2-pull` | Downloads the ten new stocks again (about 4 minutes) |
| `python run.py v2-final` | The fresh V2 test. It has been run and refuses to run again |
| `python run.py final` | The unseen V1 test. It has been run and refuses to run again |
| `python run.py v3` | Compares V2 with four steadier candidates |
| `python run.py v3-check` | Runs the frozen V3 on all past periods, and its proofs |
| `python run.py old-pull` | Downloads 2008-2015 again (about 4 minutes) |
| `python run.py old-final` | V3 on 2010-2015. It has been run and refuses to run again |
| `python run.py v4` | V4 on all years, with its checks and proofs (about 40 seconds) |
| `python run.py xray` | Fresh X-ray files for the ten stocks, and a dated prediction |
| `python run.py forward` | Writes dated predictions for the next open and scores the forward test |
| `python run.py report` | Writes `BACKTEST_REPORT.md` and `reports/` |
| `python run.py today` | Downloads fresh data to `data/live` and prints today's orders |
| `python run.py bot` | Runs the Telegram bot. Without a token it only shows the message |
| `python run.py app` | Opens the website at http://localhost:8700 |
| `python run.py all` | check, test, rules and report |

## How it works

1. **Data.** Prices, Nifty and India VIX from Yahoo Finance. Delivery data from NSE.
2. **Five factors.** Trend, Dip, Strength, Delivery and Volatility. Each votes +1, 0 or -1.
3. **Decision.** After the last close of the week. Each stock starts with 9% of the capital, and each vote adds or takes away 1%.
4. **Risk.** The stop loss sells half. One trade plans to lose at most 1%. After a 12% fall of the account, holdings are cut to half and buying stops.
5. **Trades.** At the next open, with realistic costs.

The rules are in [FINAL_RULES.md](FINAL_RULES.md), the settings in `config_final.yaml`, the code in `src/fivefold/final.py`. One page about the design and the AI log: [DESIGN_AND_AI_LOG.md](DESIGN_AND_AI_LOG.md).

Older versions (V1 to V4) are kept with their settings and results, so every step can be repeated. See [WHAT_TO_CHANGE.md](docs/older-versions/WHAT_TO_CHANGE.md) and [V4_REPORT.md](docs/older-versions/V4_REPORT.md).

## Folders

| Place | What is inside |
| --- | --- |
| `src/fivefold/` | The code, one job per file |
| `tests/` | Automatic tests with hand-worked numbers |
| `data/raw/` | Saved data, with sources and SHA-256 in `manifest.json` and our repairs in `corrections.csv` |
| `data/fresh/`, `data/old/` | The same for the ten new stocks, and for 2008-2015 |
| `data/rates/`, `data/calendar/` | RBI repo rate history with its source, and the last trading day of each week |
| `results/` | Every number used in the reports. The final rules are in `results/final/` |
| `website/` | The website: a small server in plain Python, one page, one style sheet and one script. It has a light and a dark theme |
| `reports/` | All results as plain CSV and JSON files |
| `docs/` | The first plan, progress, demo script, and the reports of older versions. See [docs/README.md](docs/README.md) |
| `demo/` | The demo video |
| `forward/` | Dated predictions, written before the market opens and never changed |
| `tools/` | The three stop settings we tried, the V1 diagnosis, the real examples used in the guides, and the program that makes the demo video |

## Limits

- The unseen test uses other stocks, but the same market period as earlier tests.
- All stocks were chosen today, so they all survived (*survivorship bias*). Holding the same stocks has the same bias, so compare against that.
- Slippage is a fixed 0.05%. Real fills can be worse. Taxes on profit are not included.
- Yahoo misses three real trading sessions (2015-11-11, 2019-02-13, 2019-03-29), 19 India VIX values and 8 Nifty values.
- Prices are from the last market close, not live.
- If you buy more of a stock you already own, the profit of this month is counted as if all shares had the first purchase date. A sale counts its whole profit or loss in the month of the sale.
- Nothing here places real orders.
